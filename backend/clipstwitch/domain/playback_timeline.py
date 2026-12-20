"""The order in which the exported video shows the source, once time effects are applied.

Without time effects, the source simply plays from start to end. Time effects change that:

- slow motion / fast forward play a part at another speed (``PlaySegment.factor``);
- a freeze frame holds one picture for a while (``FreezeSegment``);
- an instant replay, once its moment has played, rewinds it quickly (``RewindSegment``) and plays
  it again (a ``PlaySegment`` marked ``is_replay``).

The export turns this list into FFmpeg filters (``rendering/effects/playback_timeline.py``); the
preview follows the same rules (``frontend/src/composables/useTimeEffectsPlayback.ts``).
"""

from dataclasses import dataclass

from .effects import Effect, FreezeFrameEffect, InstantReplayEffect, speed_segments

# How long the rewind of an instant replay lasts, whatever the length of the moment.
REWIND_SECONDS = 0.6
# A freeze frame needs one picture after it: it is kept this far from the end.
FREEZE_END_MARGIN_SECONDS = 0.05


@dataclass(frozen=True)
class PlaySegment:
    start_seconds: float
    end_seconds: float
    factor: float = 1.0
    # Set on the second showing of an instant replay (its label is drawn over it).
    replay: InstantReplayEffect | None = None

    @property
    def output_duration_seconds(self) -> float:
        return (self.end_seconds - self.start_seconds) / self.factor


@dataclass(frozen=True)
class FreezeSegment:
    effect: FreezeFrameEffect
    at_seconds: float

    @property
    def output_duration_seconds(self) -> float:
        return self.effect.duration_seconds


@dataclass(frozen=True)
class RewindSegment:
    replay: InstantReplayEffect

    @property
    def output_duration_seconds(self) -> float:
        return REWIND_SECONDS


PlaybackSegment = PlaySegment | FreezeSegment | RewindSegment


def _insertions(effects: list[Effect], duration_seconds: float) -> list[tuple[float, list[PlaybackSegment]]]:
    """Segments added to the normal playback, with the source time they are inserted at."""
    insertions: list[tuple[float, list[PlaybackSegment]]] = []
    for effect in effects:
        if isinstance(effect, FreezeFrameEffect):
            at = min(effect.start_seconds, duration_seconds - FREEZE_END_MARGIN_SECONDS)
            if at >= 0:
                insertions.append((at, [FreezeSegment(effect=effect, at_seconds=at)]))
        elif isinstance(effect, InstantReplayEffect):
            end = min(effect.end_seconds, duration_seconds)
            if end - effect.start_seconds < 0.1:
                continue
            added: list[PlaybackSegment] = [RewindSegment(replay=effect)] if effect.show_rewind else []
            added.append(
                PlaySegment(
                    start_seconds=effect.start_seconds,
                    end_seconds=end,
                    factor=effect.replay_speed,
                    replay=effect,
                )
            )
            insertions.append((end, added))
    return sorted(insertions, key=lambda insertion: insertion[0])


def playback_segments(effects: list[Effect], duration_seconds: float) -> list[PlaybackSegment]:
    """The whole exported video, as segments in playing order."""
    insertions = _insertions(effects, duration_seconds)
    segments: list[PlaybackSegment] = []
    for play in speed_segments(effects, duration_seconds):
        cursor = play.start_seconds
        while insertions and insertions[0][0] <= play.end_seconds:
            at, added = insertions.pop(0)
            if at - cursor > 0.001:
                segments.append(PlaySegment(start_seconds=cursor, end_seconds=at, factor=play.factor))
                cursor = at
            segments.extend(added)
        if play.end_seconds - cursor > 0.001:
            segments.append(
                PlaySegment(start_seconds=cursor, end_seconds=play.end_seconds, factor=play.factor)
            )
    for _, added in insertions:  # only possible for an empty video
        segments.extend(added)
    return segments


def has_time_changes(segments: list[PlaybackSegment]) -> bool:
    """False when the video simply plays from start to end at normal speed."""
    return any(not isinstance(segment, PlaySegment) or segment.factor != 1 for segment in segments)


def output_duration(effects: list[Effect], duration_seconds: float) -> float:
    """Length of the exported video once the time effects are applied."""
    return sum(segment.output_duration_seconds for segment in playback_segments(effects, duration_seconds))
