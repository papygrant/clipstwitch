"""The last stage of the export: the finished picture and sound are played in the order given by
``domain.playback_timeline`` (slow motion, fast forward, freeze frames, instant replays).

The video and the sound are split into one copy per segment; each copy keeps only its part of the
source and is retimed, then the parts are joined in order.
"""

from pathlib import Path

from ...domain.effects import ZoomEffect, ZoomMotion
from ...domain.playback_timeline import (
    REWIND_SECONDS,
    FreezeSegment,
    PlaybackSegment,
    PlaySegment,
    has_time_changes,
)
from ..graph_builder import GraphInput
from .audio_effects import COMMON_FORMAT, SAMPLE_RATE
from .content_effects import apply_zoom
from .context import EffectRenderContext

ATEMPO_MINIMUM, ATEMPO_MAXIMUM = 0.5, 2.0
REWIND_VOLUME = 0.6
# Middle of the "REPLAY" label, as a fraction of the video's height (below the top safe zone).
REPLAY_LABEL_CENTER_Y = 0.16


def atempo_chain(factor: float) -> str:
    """``atempo`` only accepts 0.5..2: larger changes are split into several steps."""
    steps = []
    remaining = factor
    while remaining > ATEMPO_MAXIMUM:
        steps.append(ATEMPO_MAXIMUM)
        remaining /= ATEMPO_MAXIMUM
    while remaining < ATEMPO_MINIMUM:
        steps.append(ATEMPO_MINIMUM)
        remaining /= ATEMPO_MINIMUM
    steps.append(remaining)
    return ",".join(f"atempo={step:.4f}" for step in steps)


def apply_playback_timeline(
    segments: list[PlaybackSegment],
    video_label: str,
    audio_label: str | None,
    replay_labels: dict[str, Path],
    context: EffectRenderContext,
) -> tuple[str, str | None]:
    """``replay_labels``: replay effect id -> image of its "REPLAY" label."""
    if not has_time_changes(segments):
        return video_label, audio_label
    graph = context.graph
    count = len(segments)

    video_branches = [graph.new_label("timeline_v") for _ in segments]
    graph.add_chain(f"[{video_label}]split={count}" + "".join(f"[{label}]" for label in video_branches))
    video_parts = [
        _video_part(segment, branch, replay_labels, context)
        for segment, branch in zip(segments, video_branches, strict=True)
    ]
    retimed_video = graph.new_label("retimed_video")
    graph.add_chain(
        "".join(f"[{part}]" for part in video_parts)
        + f"concat=n={count}:v=1:a=0,fps={context.frame_rate:.3f}[{retimed_video}]"
    )
    if audio_label is None:
        return retimed_video, None

    audio_branches = [graph.new_label("timeline_a") for _ in segments]
    graph.add_chain(f"[{audio_label}]asplit={count}" + "".join(f"[{label}]" for label in audio_branches))
    audio_parts = [
        _audio_part(segment, branch, context)
        for segment, branch in zip(segments, audio_branches, strict=True)
    ]
    retimed_audio = graph.new_label("retimed_audio")
    graph.add_chain(
        "".join(f"[{part}]" for part in audio_parts) + f"concat=n={count}:v=0:a=1[{retimed_audio}]"
    )
    return retimed_video, retimed_audio


def _video_part(
    segment: PlaybackSegment, branch: str, replay_labels: dict[str, Path], context: EffectRenderContext
) -> str:
    graph = context.graph
    part = graph.new_label("timeline_vpart")
    if isinstance(segment, PlaySegment):
        graph.add_chain(
            f"[{branch}]trim=start={segment.start_seconds:.3f}:end={segment.end_seconds:.3f},"
            f"setpts=(PTS-STARTPTS)/{segment.factor:.4f}[{part}]"
        )
        replay = segment.replay
    elif isinstance(segment, FreezeSegment):
        hold = segment.effect.duration_seconds
        graph.add_chain(
            f"[{branch}]trim=start={segment.at_seconds:.3f},setpts=PTS-STARTPTS,trim=end_frame=1,"
            f"tpad=stop_mode=clone:stop_duration={hold:.3f},trim=duration={hold:.3f}[{part}]"
        )
        return _freeze_zoom(segment, part, context)
    else:
        replay = segment.replay
        speed_up = replay.duration_seconds / REWIND_SECONDS
        # Fewer pictures are kept before reversing them: ``reverse`` holds them all in memory.
        graph.add_chain(
            f"[{branch}]trim=start={replay.start_seconds:.3f}:end={replay.end_seconds:.3f},"
            f"setpts=(PTS-STARTPTS)/{speed_up:.4f},fps={context.frame_rate:.3f},reverse,"
            f"setpts=PTS-STARTPTS,trim=duration={REWIND_SECONDS:.3f}[{part}]"
        )
    if replay is not None and replay.id in replay_labels:
        return _with_replay_label(part, replay_labels[replay.id], context)
    return part


def _freeze_zoom(segment: FreezeSegment, label: str, context: EffectRenderContext) -> str:
    effect = segment.effect
    if effect.zoom_factor < 1.05:
        return label
    zoom = ZoomEffect(
        start_seconds=0,
        duration_seconds=effect.duration_seconds,
        zoom_factor=effect.zoom_factor,
        target=effect.target,
        center_x=effect.center_x,
        center_y=effect.center_y,
        motion=ZoomMotion.PROGRESSIVE,
    )
    return apply_zoom(zoom, context, label)


def _with_replay_label(video_label: str, image: Path, context: EffectRenderContext) -> str:
    graph = context.graph
    input_index = graph.add_input(
        GraphInput(path=image.name, options=("-loop", "1", "-framerate", f"{context.frame_rate:.3f}"))
    )
    output = graph.new_label("replay_label")
    center_y = round(context.canvas_height * REPLAY_LABEL_CENTER_Y)
    graph.add_chain(
        f"[{video_label}][{input_index}:v]overlay=x=(W-w)/2:y={center_y}-h/2:shortest=1[{output}]"
    )
    return output


def _audio_part(segment: PlaybackSegment, branch: str, context: EffectRenderContext) -> str:
    graph = context.graph
    part = graph.new_label("timeline_apart")
    duration = segment.output_duration_seconds
    if isinstance(segment, PlaySegment):
        tempo = "" if segment.factor == 1 else f",{atempo_chain(segment.factor)}"
        filters = (
            f"[{branch}]atrim=start={segment.start_seconds:.3f}:end={segment.end_seconds:.3f},"
            f"asetpts=PTS-STARTPTS{tempo}"
        )
    elif isinstance(segment, FreezeSegment):
        # The picture stops, so does the sound. The branch is still read to its end.
        graph.add_chain(f"[{branch}]anullsink")
        filters = f"anullsrc=r={SAMPLE_RATE}:cl=stereo,{COMMON_FORMAT}"
    else:
        replay = segment.replay
        filters = (
            f"[{branch}]atrim=start={replay.start_seconds:.3f}:end={replay.end_seconds:.3f},"
            f"asetpts=PTS-STARTPTS,areverse,{atempo_chain(replay.duration_seconds / REWIND_SECONDS)},"
            f"volume={REWIND_VOLUME}"
        )
    # Every part gets exactly the length of its picture, so sound and picture stay in step.
    graph.add_chain(f"{filters},apad,atrim=duration={duration:.3f},asetpts=PTS-STARTPTS[{part}]")
    return part
