"""The sound of the exported video: the clip's own sound, the background music, the sound
effects, then the loudness evened out."""

from dataclasses import dataclass
from pathlib import Path

from ...domain.effects import Effect, SoundEffect
from ...domain.project import AudioSettings
from ..graph_builder import GraphInput
from .context import EffectRenderContext

SAMPLE_RATE = 48000
# Every sound is brought to the same format before being mixed.
COMMON_FORMAT = f"aresample={SAMPLE_RATE},aformat=sample_rates={SAMPLE_RATE}:channel_layouts=stereo"
# How the music gets quieter under the voice: above the threshold, the music is compressed hard.
DUCKING_FILTER = "sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400"
# The level YouTube, TikTok and Instagram bring every video to (integrated loudness, LUFS).
LOUDNESS_FILTER = "loudnorm=I=-14:TP=-1.5:LRA=11"


@dataclass(frozen=True)
class AudioSources:
    settings: AudioSettings
    # The music file, when the chosen music still exists in the media library.
    music_path: Path | None = None


def build_audio(
    effects: list[Effect],
    sounds: dict[str, Path],
    audio: AudioSources,
    source_has_audio: bool,
    context: EffectRenderContext,
) -> str | None:
    """Label of the final sound, or ``None`` when the video has no sound at all."""
    sound_effects = [effect for effect in effects if isinstance(effect, SoundEffect) and effect.id in sounds]
    if not source_has_audio and not sound_effects and audio.music_path is None:
        return None

    mixed = _clip_sound(source_has_audio, context)
    if audio.music_path is not None:
        mixed = _add_music(mixed, audio, source_has_audio, context)
    if sound_effects:
        mixed = _add_sound_effects(mixed, sound_effects, sounds, context)
    if audio.settings.normalize_loudness:
        normalized = context.graph.new_label("audio_loudness")
        # loudnorm works at 192 kHz: come back to the common rate afterwards.
        context.graph.add_chain(f"[{mixed}]{LOUDNESS_FILTER},{COMMON_FORMAT}[{normalized}]")
        mixed = normalized
    return mixed


def _clip_sound(source_has_audio: bool, context: EffectRenderContext) -> str:
    """The clip's own sound, or silence of the right length when it has none."""
    label = context.graph.new_label("audio_base")
    if source_has_audio:
        context.graph.add_chain(f"[0:a:0]{COMMON_FORMAT}[{label}]")
    else:
        context.graph.add_chain(
            f"anullsrc=r={SAMPLE_RATE}:cl=stereo,atrim=duration={context.duration_seconds:.3f}[{label}]"
        )
    return label


def _add_music(
    clip_sound: str, audio: AudioSources, source_has_audio: bool, context: EffectRenderContext
) -> str:
    """Loop the music under the whole clip, quieter while the clip's own sound is loud."""
    graph = context.graph
    assert audio.music_path is not None
    input_index = graph.add_input(
        GraphInput(path=str(audio.music_path.resolve()), options=("-stream_loop", "-1"))
    )
    music = graph.new_label("music")
    graph.add_chain(
        f"[{input_index}:a:0]{COMMON_FORMAT},atrim=duration={context.duration_seconds:.3f},asetpts=PTS-STARTPTS,"
        f"volume={audio.settings.music_volume:.2f}[{music}]"
    )
    voice = clip_sound
    if audio.settings.duck_music_under_voice and source_has_audio:
        voice, voice_for_ducking, ducked = (
            graph.new_label(name) for name in ("voice", "voice_key", "music_ducked")
        )
        graph.add_chain(f"[{clip_sound}]asplit=2[{voice}][{voice_for_ducking}]")
        graph.add_chain(f"[{music}][{voice_for_ducking}]{DUCKING_FILTER}[{ducked}]")
        music = ducked
    mixed = graph.new_label("with_music")
    graph.add_chain(f"[{voice}][{music}]amix=inputs=2:duration=first:normalize=0[{mixed}]")
    return mixed


def _add_sound_effects(
    base: str, sound_effects: list[SoundEffect], sounds: dict[str, Path], context: EffectRenderContext
) -> str:
    graph = context.graph
    mixed_inputs = [base]
    for effect in sound_effects:
        input_index = graph.add_input(GraphInput(path=str(sounds[effect.id].resolve())))
        delay_ms = round(effect.start_seconds * 1000)
        label = graph.new_label("sound")
        graph.add_chain(
            f"[{input_index}:a:0]atrim=duration={effect.duration_seconds:.3f},asetpts=PTS-STARTPTS,"
            f"{COMMON_FORMAT},volume={effect.volume:.2f},adelay={delay_ms}:all=1[{label}]"
        )
        mixed_inputs.append(label)
    mixed = graph.new_label("audio_mixed")
    inputs = "".join(f"[{label}]" for label in mixed_inputs)
    graph.add_chain(f"{inputs}amix=inputs={len(mixed_inputs)}:duration=first:normalize=0[{mixed}]")
    return mixed
