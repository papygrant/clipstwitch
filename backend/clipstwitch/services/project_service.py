"""Use cases of the editor. The API calls these; they coordinate storage, analysis and rendering."""

import shutil
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

from ..analysis.scene_analyzer import SceneAnalyzer
from ..domain.effects import normalize_effects
from ..domain.layout import get_layout
from ..domain.project import ExportedVideo, Project, ProjectEdit, new_id
from ..domain.scene_timeline import normalize_timeline, whole_video_scene
from ..jobs.job_manager import Job, JobKind, JobManager, ProgressReporter
from ..media.clip_downloader import ClipDownloader
from ..media.file_names import safe_file_stem, unique_path
from ..media.probe import probe_video
from ..rendering.render_pipeline import RenderRequest, VerticalVideoRenderer
from ..storage.project_repository import ProjectRepository
from ..transcription.cue_builder import build_cues
from ..transcription.transcriber import Transcriber
from .preferences_service import PreferencesService

UPLOAD_CHUNK_BYTES = 8 * 1024 * 1024


class ProjectService:
    def __init__(
        self,
        repository: ProjectRepository,
        preferences: PreferencesService,
        jobs: JobManager,
        scene_analyzer_factory: Callable[[], SceneAnalyzer],
        transcriber: Transcriber,
        renderer: VerticalVideoRenderer,
        clip_downloader: ClipDownloader,
        ffprobe_binary: str,
    ):
        self._repository = repository
        self._preferences = preferences
        self._jobs = jobs
        # Built on first analysis: loading the face model is slow and not always needed.
        self._scene_analyzer_factory = scene_analyzer_factory
        self._scene_analyzer: SceneAnalyzer | None = None
        self._transcriber = transcriber
        self._renderer = renderer
        self._clip_downloader = clip_downloader
        self._ffprobe_binary = ffprobe_binary

    # --- creating projects -------------------------------------------------------------

    def create_from_upload(self, original_filename: str, video_stream: BinaryIO) -> Project:
        """Copy an uploaded video into the horizontal clips folder and open a project on it."""
        original = Path(original_filename)
        source_path = unique_path(
            self._preferences.sources_dir(), safe_file_stem(original.stem), original.suffix.lower() or ".mp4"
        )
        with source_path.open("wb") as destination:
            shutil.copyfileobj(video_stream, destination, length=UPLOAD_CHUNK_BYTES)
        try:
            return self._create_project(source_path, name=original.stem)
        except Exception:
            source_path.unlink(missing_ok=True)
            raise

    def start_import_from_url(self, url: str) -> Job:
        """Download a clip from its link (Twitch, YouTube...) then open a project on it."""

        def import_clip(report_progress: ProgressReporter) -> dict:
            clip = self._clip_downloader.download(url, self._preferences.sources_dir(), report_progress)
            report_progress(0.97, "Création du projet")
            project = self._create_project(clip.path, name=clip.title)
            return {"project_id": project.id}

        return self._jobs.submit(project_id=None, kind=JobKind.IMPORT, task=import_clip)

    def _create_project(self, source_path: Path, name: str) -> Project:
        source = probe_video(source_path, self._ffprobe_binary)
        project = Project(name=name, source=source, source_path=source_path.resolve())
        project.scenes = [whole_video_scene(source, get_layout(project.layout_id))]
        return self._repository.save(project)

    # --- reading and editing -------------------------------------------------------------

    def list_projects(self) -> list[Project]:
        return self._repository.list_all()

    def get_project(self, project_id: str) -> Project:
        return self._repository.get(project_id)

    def update_project(self, project_id: str, edit: ProjectEdit) -> Project:
        project = edit.apply_to(self._repository.get(project_id))
        get_layout(project.layout_id)  # rejects unknown layouts
        project.scenes = normalize_timeline(project.scenes, project.source.duration_seconds)
        project.effects = normalize_effects(project.effects, project.source.duration_seconds)
        return self._repository.save(project)

    def delete_project(self, project_id: str) -> None:
        """Forget the project; the horizontal and vertical videos stay in their folders."""
        self._repository.delete(project_id)

    def source_path(self, project_id: str) -> Path:
        source_path = self._repository.get(project_id).source_path
        if not source_path.is_file():
            raise FileNotFoundError(f"La vidéo source a été déplacée ou supprimée : {source_path}")
        return source_path

    def export_path(self, project_id: str, export_id: str) -> Path:
        project = self._repository.get(project_id)
        export = next((export for export in project.exports if export.id == export_id), None)
        if export is None or not export.path.is_file():
            raise FileNotFoundError(export_id)
        return export.path

    # --- background jobs -----------------------------------------------------------------

    def start_analysis(self, project_id: str) -> Job:
        project = self._repository.get(project_id)

        def analyze(report_progress: ProgressReporter) -> dict:
            report_progress(0.0, "Chargement du détecteur de visage")
            scenes = self._get_scene_analyzer().analyze(
                project.source_path, project.source, get_layout(project.layout_id), report_progress
            )
            self.update_project(project_id, ProjectEdit(scenes=scenes))
            return {"scene_count": len(scenes)}

        return self._jobs.submit(project_id, JobKind.ANALYSIS, analyze)

    def start_transcription(self, project_id: str) -> Job:
        project = self._repository.get(project_id)

        def transcribe(report_progress: ProgressReporter) -> dict:
            words = self._transcriber.transcribe(project.source_path, report_progress)
            cues = build_cues(words)
            self.update_project(project_id, ProjectEdit(subtitles=cues))
            return {"cue_count": len(cues)}

        return self._jobs.submit(project_id, JobKind.TRANSCRIPTION, transcribe)

    def start_render(self, project_id: str) -> Job:
        project = self._repository.get(project_id)
        output_path = unique_path(
            self._preferences.exports_dir(), f"{safe_file_stem(project.name)} - vertical", ".mp4"
        )
        request = RenderRequest(
            project=project,
            source_path=project.source_path,
            output_path=output_path,
            work_dir=self._repository.work_dir(project_id),
        )

        def render(report_progress: ProgressReporter) -> dict:
            self._renderer.render(request, report_progress)
            export = ExportedVideo(id=new_id(), path=output_path)
            self._record_export(project_id, export)
            return {"export_id": export.id, "path": str(output_path)}

        return self._jobs.submit(project_id, JobKind.RENDER, render)

    # --- helpers -------------------------------------------------------------------------

    def _get_scene_analyzer(self) -> SceneAnalyzer:
        if self._scene_analyzer is None:
            self._scene_analyzer = self._scene_analyzer_factory()
        return self._scene_analyzer

    def _record_export(self, project_id: str, export: ExportedVideo) -> None:
        project = self._repository.get(project_id)
        project.exports = [export, *project.exports]
        self._repository.save(project)
