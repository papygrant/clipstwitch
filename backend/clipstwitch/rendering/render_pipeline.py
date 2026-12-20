"""Exports a project as a vertical MP4: prepares the overlays, builds the graph, runs FFmpeg."""

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from ..domain.layout import get_layout
from ..domain.project import Project
from ..domain.trim import TrimmedTimeline, trimmed_timeline
from .effects.assets import EffectAssetPreparer, PreparedEffectAssets
from .effects.audio_effects import AudioSources
from .ffmpeg_runner import FfmpegError, run_ffmpeg
from .filter_graph import FilterGraph, OverlayImage, OverlayInputs, build_filter_graph
from .overlay_composer import OverlayComposer
from .text_card_renderer import TextCardRenderer
from .video_encoders import FALLBACK_VIDEO_ENCODER, encoder_arguments

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[float, str], None]

OVERLAY_FILENAME = "overlay.png"
INTRO_TEXT_FILENAME = "intro.png"
END_SCREEN_FILENAME = "end_screen.png"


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
        self,
        fonts_dir: Path,
        overlay_composer: OverlayComposer,
        effect_assets: EffectAssetPreparer,
        ffmpeg_binary: str,
        video_encoder: str,
    ):
        self._fonts_dir = fonts_dir
        self._effect_assets = effect_assets
        self._ffmpeg_binary = ffmpeg_binary
        self._video_encoder = video_encoder
        self._overlay_composer = overlay_composer
        self._text_card_renderer = TextCardRenderer(fonts_dir)

    def render(self, request: RenderRequest, report_progress: ProgressCallback) -> None:
        project = request.project
        if not project.scenes:
            raise ValueError("Le projet n'a aucune scène à exporter.")
        report_progress(0.01, "Préparation de l'habillage")
        timeline = trimmed_timeline(project)
        overlays = self._prepare_overlays(project, timeline.duration_seconds, request.work_dir)
        effect_assets = self._effect_assets.prepare(
            timeline.effects, get_layout(project.layout_id), request.work_dir
        )
        graph = self._filter_graph(project, timeline, overlays, effect_assets)
        arguments = self._ffmpeg_arguments(request, timeline, graph)

        def on_ffmpeg_progress(progress: float) -> None:
            report_progress(0.02 + 0.97 * progress, "Encodage de la vidéo")

        try:
            self._run(arguments(self._video_encoder), request, graph.duration_seconds, on_ffmpeg_progress)
        except FfmpegError:
            if self._video_encoder == FALLBACK_VIDEO_ENCODER:
                raise
            logger.warning("Encoder %s failed, retrying with %s", self._video_encoder, FALLBACK_VIDEO_ENCODER)
            report_progress(0.02, "Encodeur GPU indisponible, encodage sur le processeur")
            self._run(arguments(FALLBACK_VIDEO_ENCODER), request, graph.duration_seconds, on_ffmpeg_progress)

    def _run(
        self,
        arguments: list[str],
        request: RenderRequest,
        duration_seconds: float,
        on_progress: Callable[[float], None],
    ) -> None:
        run_ffmpeg(
            arguments,
            working_dir=request.work_dir,
            expected_duration_seconds=duration_seconds,
            on_progress=on_progress,
            ffmpeg_binary=self._ffmpeg_binary,
        )

    def _prepare_overlays(self, project: Project, duration_seconds: float, work_dir: Path) -> OverlayInputs:
        layout = get_layout(project.layout_id)
        images: list[OverlayImage] = []
        if not self._overlay_composer.is_empty(project.branding, project.frame):
            overlay = self._overlay_composer.compose(project.branding, project.frame, layout)
            overlay.save(work_dir / OVERLAY_FILENAME)
            images.append(OverlayImage(OVERLAY_FILENAME))

        intro = project.intro_text
        if intro.is_visible:
            self._text_card_renderer.render(intro, layout).save(work_dir / INTRO_TEXT_FILENAME)
            images.append(
                OverlayImage(
                    INTRO_TEXT_FILENAME,
                    end_seconds=min(intro.duration_seconds, duration_seconds),
                    fade_out_seconds=intro.fade_out_seconds,
                )
            )

        end_screen = project.end_screen
        if end_screen.is_visible:
            self._text_card_renderer.render(end_screen, layout).save(work_dir / END_SCREEN_FILENAME)
            images.append(
                OverlayImage(
                    END_SCREEN_FILENAME,
                    start_seconds=max(duration_seconds - end_screen.duration_seconds, 0),
                    fade_in_seconds=end_screen.fade_in_seconds,
                )
            )

        return OverlayInputs(images=images)

    def _filter_graph(
        self,
        project: Project,
        timeline: TrimmedTimeline,
        overlays: OverlayInputs,
        effect_assets: PreparedEffectAssets,
    ) -> FilterGraph:
        music_id = project.audio.music_media_id
        audio = AudioSources(
            settings=project.audio,
            music_path=self._effect_assets.sound_path(music_id) if music_id else None,
        )
        # FFmpeg reads only the trimmed part of the source: for the graph, that is the whole video.
        trimmed_source = project.source.model_copy(update={"duration_seconds": timeline.duration_seconds})
        return build_filter_graph(
            timeline.scenes,
            trimmed_source,
            get_layout(project.layout_id),
            overlays,
            timeline.effects,
            effect_assets,
            audio,
        )

    @staticmethod
    def _ffmpeg_arguments(
        request: RenderRequest, timeline: TrimmedTimeline, graph: FilterGraph
    ) -> Callable[[str], list[str]]:
        # Seeking before ``-i`` reads only the trimmed part (and is frame accurate when re-encoding).
        trim = ["-ss", f"{timeline.start_seconds:.3f}", "-t", f"{timeline.duration_seconds:.3f}"]
        inputs = [*trim, "-i", str(request.source_path.resolve())]
        for graph_input in graph.inputs:
            inputs += graph_input.arguments()
        audio = ["-map", f"[{graph.audio_label}]", "-c:a", "aac", "-b:a", "192k"] if graph.audio_label else []

        def for_encoder(encoder: str) -> list[str]:
            return [
                *inputs,
                "-filter_complex",
                graph.text,
                "-map",
                f"[{graph.video_label}]",
                *audio,
                *encoder_arguments(encoder),
                "-movflags",
                "+faststart",
                "-t",
                f"{graph.duration_seconds:.3f}",
                str(request.output_path.resolve()),
            ]

        return for_encoder
