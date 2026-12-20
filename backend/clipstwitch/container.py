"""Wires the application together: the single place where concrete implementations are chosen."""

from collections.abc import Callable
from dataclasses import dataclass

from .analysis.face_detection import create_face_detector
from .analysis.scene_analyzer import SceneAnalyzer
from .domain.preferences import StoragePreferences
from .jobs.job_manager import JobManager
from .media.clip_downloader import ClipDownloader, YtDlpClipDownloader
from .rendering.effects.assets import EffectAssetPreparer
from .rendering.intro_text_renderer import IntroTextRenderer
from .rendering.overlay_composer import OverlayComposer
from .rendering.render_pipeline import VerticalVideoRenderer
from .services.preferences_service import PreferencesService
from .services.project_service import ProjectService
from .services.template_service import TemplateService
from .settings import Settings
from .storage.frame_library import FrameLibrary
from .storage.media_library import MediaLibrary
from .storage.preferences_repository import PreferencesRepository
from .storage.project_repository import ProjectRepository
from .storage.template_repository import TemplateRepository
from .transcription.faster_whisper_transcriber import FasterWhisperTranscriber
from .transcription.transcriber import Transcriber


@dataclass
class Container:
    settings: Settings
    jobs: JobManager
    preferences: PreferencesService
    projects: ProjectService
    templates: TemplateService
    frames: FrameLibrary
    media: MediaLibrary
    effect_assets: EffectAssetPreparer
    overlay_composer: OverlayComposer
    intro_text_renderer: IntroTextRenderer


@dataclass(frozen=True)
class ExternalTools:
    """The parts that talk to the outside world (AI models, the Internet, the user's folders).

    Left empty, the real ones are used; tests pass fakes instead.
    """

    scene_analyzer_factory: Callable[[], SceneAnalyzer] | None = None
    transcriber: Transcriber | None = None
    clip_downloader: ClipDownloader | None = None
    default_folders: StoragePreferences | None = None


def build_container(settings: Settings, tools: ExternalTools | None = None) -> Container:
    tools = tools or ExternalTools()
    jobs = JobManager()
    repository = ProjectRepository(settings.projects_dir)
    preferences = PreferencesService(PreferencesRepository(settings.preferences_file, tools.default_folders))
    frames = FrameLibrary(settings.builtin_frames_dir, settings.user_frames_dir)
    overlay_composer = OverlayComposer(settings.fonts_dir, frames)
    media = MediaLibrary(settings.media_dir, settings.ffprobe_binary)
    effect_assets = EffectAssetPreparer(settings.fonts_dir, media)
    renderer = VerticalVideoRenderer(
        fonts_dir=settings.fonts_dir,
        overlay_composer=overlay_composer,
        effect_assets=effect_assets,
        ffmpeg_binary=settings.ffmpeg_binary,
        video_encoder=settings.video_encoder,
    )
    transcriber = tools.transcriber or FasterWhisperTranscriber(
        model_size=settings.whisper_model,
        device=settings.whisper_device,
        language=settings.whisper_language,
        models_dir=settings.models_dir,
    )
    projects = ProjectService(
        repository=repository,
        preferences=preferences,
        jobs=jobs,
        scene_analyzer_factory=tools.scene_analyzer_factory
        or (lambda: SceneAnalyzer(create_face_detector(settings.models_dir))),
        transcriber=transcriber,
        renderer=renderer,
        clip_downloader=tools.clip_downloader or YtDlpClipDownloader(),
        ffprobe_binary=settings.ffprobe_binary,
    )
    return Container(
        settings=settings,
        jobs=jobs,
        preferences=preferences,
        projects=projects,
        templates=TemplateService(TemplateRepository(settings.templates_file), repository),
        frames=frames,
        media=media,
        effect_assets=effect_assets,
        overlay_composer=overlay_composer,
        intro_text_renderer=IntroTextRenderer(settings.fonts_dir),
    )
