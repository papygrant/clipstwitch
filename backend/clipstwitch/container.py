"""Wires the application together: the single place where concrete implementations are chosen."""

from dataclasses import dataclass

from .analysis.face_detection import create_face_detector
from .analysis.scene_analyzer import SceneAnalyzer
from .jobs.job_manager import JobManager
from .media.clip_downloader import YtDlpClipDownloader
from .rendering.banner_renderer import BannerRenderer
from .rendering.render_pipeline import VerticalVideoRenderer
from .services.preferences_service import PreferencesService
from .services.project_service import ProjectService
from .settings import Settings
from .storage.preferences_repository import PreferencesRepository
from .storage.project_repository import ProjectRepository
from .transcription.faster_whisper_transcriber import FasterWhisperTranscriber


@dataclass
class Container:
    settings: Settings
    jobs: JobManager
    preferences: PreferencesService
    projects: ProjectService
    banner_renderer: BannerRenderer


def build_container(settings: Settings) -> Container:
    jobs = JobManager()
    repository = ProjectRepository(settings.projects_dir)
    preferences = PreferencesService(PreferencesRepository(settings.preferences_file))
    renderer = VerticalVideoRenderer(
        fonts_dir=settings.fonts_dir,
        ffmpeg_binary=settings.ffmpeg_binary,
        video_encoder=settings.video_encoder,
    )
    transcriber = FasterWhisperTranscriber(
        model_size=settings.whisper_model,
        device=settings.whisper_device,
        language=settings.whisper_language,
        models_dir=settings.models_dir,
    )
    projects = ProjectService(
        repository=repository,
        preferences=preferences,
        jobs=jobs,
        scene_analyzer_factory=lambda: SceneAnalyzer(create_face_detector(settings.models_dir)),
        transcriber=transcriber,
        renderer=renderer,
        clip_downloader=YtDlpClipDownloader(),
        ffprobe_binary=settings.ffprobe_binary,
    )
    return Container(
        settings=settings,
        jobs=jobs,
        preferences=preferences,
        projects=projects,
        banner_renderer=BannerRenderer(settings.fonts_dir),
    )
