"""Slow motion and fast forward: the last stage, applied to the finished picture and sound.

The video is cut into segments of constant speed (see ``domain.effects.speed_segments``); each
segment's timestamps are stretched, and its sound is slowed or sped up without changing pitch.
"""

from ...domain.effects import SpeedSegment
from .context import EffectRenderContext

ATEMPO_MINIMUM, ATEMPO_MAXIMUM = 0.5, 2.0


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


def apply_speed_ramp(
    segments: list[SpeedSegment], video_label: str, audio_label: str | None, context: EffectRenderContext
) -> tuple[str, str | None]:
    if all(segment.factor == 1 for segment in segments):
        return video_label, audio_label
    graph = context.graph
    count = len(segments)

    video_branches = [graph.new_label("speed_v") for _ in segments]
    graph.add_chain(f"[{video_label}]split={count}" + "".join(f"[{label}]" for label in video_branches))
    video_parts = []
    for segment, branch in zip(segments, video_branches, strict=True):
        part = graph.new_label("speed_vpart")
        graph.add_chain(
            f"[{branch}]trim=start={segment.start_seconds:.3f}:end={segment.end_seconds:.3f},"
            f"setpts=(PTS-STARTPTS)/{segment.factor:.4f}[{part}]"
        )
        video_parts.append(part)
    retimed_video = graph.new_label("retimed_video")
    graph.add_chain(
        "".join(f"[{part}]" for part in video_parts)
        + f"concat=n={count}:v=1:a=0,fps={context.frame_rate:.3f}[{retimed_video}]"
    )
    if audio_label is None:
        return retimed_video, None

    audio_branches = [graph.new_label("speed_a") for _ in segments]
    graph.add_chain(f"[{audio_label}]asplit={count}" + "".join(f"[{label}]" for label in audio_branches))
    audio_parts = []
    for segment, branch in zip(segments, audio_branches, strict=True):
        part = graph.new_label("speed_apart")
        tempo = "" if segment.factor == 1 else f",{atempo_chain(segment.factor)}"
        graph.add_chain(
            f"[{branch}]atrim=start={segment.start_seconds:.3f}:end={segment.end_seconds:.3f},"
            f"asetpts=PTS-STARTPTS{tempo}[{part}]"
        )
        audio_parts.append(part)
    retimed_audio = graph.new_label("retimed_audio")
    graph.add_chain(
        "".join(f"[{part}]" for part in audio_parts) + f"concat=n={count}:v=0:a=1[{retimed_audio}]"
    )
    return retimed_video, retimed_audio
