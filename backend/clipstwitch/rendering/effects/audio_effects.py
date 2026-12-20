"""Mixes the sound effects with the clip's own sound."""

from pathlib import Path

from ...domain.effects import Effect, SoundEffect
from ..graph_builder import GraphInput
from .context import EffectRenderContext

SAMPLE_RATE = 48000


def build_audio(
    effects: list[Effect], sounds: dict[str, Path], source_has_audio: bool, context: EffectRenderContext
) -> str | None:
    """Label of the mixed sound, or ``None`` when the video has no sound at all."""
    graph = context.graph
    sound_effects = [effect for effect in effects if isinstance(effect, SoundEffect) and effect.id in sounds]
    if not source_has_audio and not sound_effects:
        return None

    base = graph.new_label("audio_base")
    if source_has_audio:
        graph.add_chain(f"[0:a:0]aresample={SAMPLE_RATE}[{base}]")
    else:
        graph.add_chain(
            f"anullsrc=r={SAMPLE_RATE}:cl=stereo,atrim=duration={context.duration_seconds:.3f}[{base}]"
        )
    if not sound_effects:
        return base

    mixed_inputs = [base]
    for effect in sound_effects:
        input_index = graph.add_input(GraphInput(path=str(sounds[effect.id].resolve())))
        delay_ms = round(effect.start_seconds * 1000)
        label = graph.new_label("sound")
        graph.add_chain(
            f"[{input_index}:a:0]atrim=duration={effect.duration_seconds:.3f},asetpts=PTS-STARTPTS,"
            f"aresample={SAMPLE_RATE},volume={effect.volume:.2f},adelay={delay_ms}:all=1[{label}]"
        )
        mixed_inputs.append(label)
    mixed = graph.new_label("audio_mixed")
    inputs = "".join(f"[{label}]" for label in mixed_inputs)
    graph.add_chain(f"{inputs}amix=inputs={len(mixed_inputs)}:duration=first:normalize=0[{mixed}]")
    return mixed
