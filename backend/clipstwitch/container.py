"""Wires the application together: the single place where concrete implementations are chosen."""

from dataclasses import dataclass

from .analysis.face_detection import create_face_detector
from .analysis.scene_analyzer import SceneAnalyzer
from .jobs.job_manager import JobManager
from .media.clip_downloader import YtDlpClipDownloader
from .rendering.intro_text_renderer import IntroTextRenderer
from .rendering.overlay_composer import OverlayComposer
from .rendering.render_pipeline import VerticalVideoRenderer
from .services.preferences_service import PreferencesService
from .services.project_service import ProjectService
from .services.template_service import TemplateService
from .settings import Settings
from .storage.frame_library import FrameLibrary
from .storage.preferences_repository import PreferencesRepository
from .storage.project_repository import ProjectRepository
from .storage.template_repository import TemplateRepository
from .transcription.faster_whisper_transcriber import FasterWhisperTranscriber


@dataclass
class Container:
    settings: Settings
    jobs: JobManager
    preferences: PreferencesService
    projects: ProjectService
    templates: TemplateService
    frames: FrameLibrary
    overlay_composer: OverlayComposer
    intro_text_renderer: IntroTextRenderer


def build_container(settings: Settings) -> Container:
    jobs = JobManager()
    repository = ProjectRepository(settings.projects_dir)
    preferences = PreferencesService(PreferencesRepository(settings.preferences_file))
    frames = FrameLibrary(settings.builtin_frames_dir, settings.user_frames_dir)
    overlay_composer = OverlayComposer(settings.fonts_dir, frames)
    renderer = VerticalVideoRenderer(
        fonts_dir=settings.fonts_dir,
        overlay_composer=overlay_composer,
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
        templates=TemplateService(TemplateRepository(settings.templates_file), repository),
        frames=frames,
        overlay_composer=overlay_composer,
        intro_text_renderer=IntroTextRenderer(settings.fonts_dir),
    )
