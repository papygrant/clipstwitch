"""Exports a project as a vertical MP4: prepares the overlays, builds the graph, runs FFmpeg."""

import logging
import shutil
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ..domain.layout import get_layout
from ..domain.project import Project
from ..domain.scene_timeline import normalize_timeline
from .ass_subtitles import build_ass_document
from .ffmpeg_runner import FfmpegError, run_ffmpeg
from .filter_graph import OverlayImage, OverlayInputs, build_filter_graph
from .intro_text_renderer import IntroTextRenderer
from .overlay_composer import OverlayComposer
from .video_encoders import FALLBACK_VIDEO_ENCODER, encoder_arguments

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]

OVERLAY_FILENAME = "overlay.png"
INTRO_TEXT_FILENAME = "intro.png"
SUBTITLES_FILENAME = "subtitles.ass"
FONTS_DIRNAME = "fonts"


@dataclass(frozen=True)
class RenderRequest:
    project: Project
    source_path: Path
    output_path: Path
    # Folder for intermediate files. FFmpeg runs inside it so that filter arguments only
    # contain short relative names (Windows paths like C:\... break FFmpeg filter syntax).
    work_dir: Path


class VerticalVideoRenderer:
    def __init__(
        self, fonts_dir: Path, overlay_composer: OverlayComposer, ffmpeg_binary: str, video_encoder: str
    ):
        self._fonts_dir = fonts_dir
        self._ffmpeg_binary = ffmpeg_binary
        self._video_encoder = video_encoder
        self._overlay_composer = overlay_composer
        self._intro_text_renderer = IntroTextRenderer(fonts_dir)

    def render(self, request: RenderRequest, report_progress: ProgressCallback) -> None:
        project = request.project
        if not project.scenes:
            raise ValueError("Le projet n'a aucune scène à exporter.")
        report_progress(0.01, "Préparation de l'habillage")
        overlays = self._prepare_overlays(project, request.work_dir)
        arguments = self._ffmpeg_arguments(request, overlays)

        def on_ffmpeg_progress(progress: float) -> None:
            report_progress(0.02 + 0.97 * progress, "Encodage de la vidéo")

        try:
            self._run(arguments(self._video_encoder), request, on_ffmpeg_progress)
        except FfmpegError:
            if self._video_encoder == FALLBACK_VIDEO_ENCODER:
                raise
            logger.warning("Encoder %s failed, retrying with %s", self._video_encoder, FALLBACK_VIDEO_ENCODER)
            report_progress(0.02, "Encodeur GPU indisponible, encodage sur le processeur")
            self._run(arguments(FALLBACK_VIDEO_ENCODER), request, on_ffmpeg_progress)

    def _run(
        self, arguments: list[str], request: RenderRequest, on_progress: Callable[[float], None]
    ) -> None:
        run_ffmpeg(
            arguments,
            working_dir=request.work_dir,
            expected_duration_seconds=request.project.source.duration_seconds,
            on_progress=on_progress,
            ffmpeg_binary=self._ffmpeg_binary,
        )

    def _prepare_overlays(self, project: Project, work_dir: Path) -> OverlayInputs:
        layout = get_layout(project.layout_id)
        images: list[OverlayImage] = []
        if not self._overlay_composer.is_empty(project.branding, project.frame):
            overlay = self._overlay_composer.compose(project.branding, project.frame, layout)
            overlay.save(work_dir / OVERLAY_FILENAME)
            images.append(OverlayImage(OVERLAY_FILENAME))

        intro = project.intro_text
        if intro.is_visible:
            self._intro_text_renderer.render(intro, layout).save(work_dir / INTRO_TEXT_FILENAME)
            images.append(
                OverlayImage(
                    INTRO_TEXT_FILENAME,
                    visible_seconds=min(intro.duration_seconds, project.source.duration_seconds),
                    fade_out_seconds=intro.fade_out_seconds,
                )
            )

        subtitles_filename = None
        if project.subtitle_style.enabled and project.subtitles:
            document = build_ass_document(project.subtitles, project.subtitle_style, layout)
            (work_dir / SUBTITLES_FILENAME).write_text(document, encoding="utf-8")
            shutil.copytree(self._fonts_dir, work_dir / FONTS_DIRNAME, dirs_exist_ok=True)
            subtitles_filename = SUBTITLES_FILENAME

        return OverlayInputs(
            images=images, subtitles_filename=subtitles_filename, fonts_dirname=FONTS_DIRNAME
        )

    def _ffmpeg_arguments(
        self, request: RenderRequest, overlays: OverlayInputs
    ) -> Callable[[str], list[str]]:
        project = request.project
        layout = get_layout(project.layout_id)
        scenes = normalize_timeline(project.scenes, project.source.duration_seconds)
        filter_graph = build_filter_graph(scenes, project.source, layout, overlays)

        inputs = ["-i", str(request.source_path.resolve())]
        frame_rate = f"{project.source.frame_rate:.3f}"
        for image in overlays.images:
            inputs += ["-loop", "1", "-framerate", frame_rate, "-i", image.filename]
        audio = ["-map", "0:a:0", "-c:a", "aac", "-b:a", "192k"] if project.source.has_audio else []

        def for_encoder(encoder: str) -> list[str]:
            return [
                *inputs,
                "-filter_complex",
                filter_graph,
                "-map",
                "[video_out]",
                *audio,
                *encoder_arguments(encoder),
                "-movflags",
                "+faststart",
                "-t",
                f"{project.source.duration_seconds:.3f}",
                str(request.output_path.resolve()),
            ]

        return for_encoder
