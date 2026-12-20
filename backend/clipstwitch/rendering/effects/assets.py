"""Prepares the files that effects need: the text images, the resized stickers, the sounds."""

from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image

from ...domain.effects import Effect, InstantReplayEffect, SoundEffect, StickerEffect, TextEffect
from ...domain.layout import VerticalLayout
from ...storage.media_library import MediaLibrary, MediaNotFoundError
from ..text_box import TextBoxRenderer, TextBoxStyle

TEXT_MAXIMUM_WIDTH_RATIO = 0.92
REPLAY_LABEL_TEXT = "REPLAY"
REPLAY_LABEL_STYLE = TextBoxStyle(
    font_family="Inter Black",
    font_size=72,
    text_color="#FFFFFF",
    show_background=True,
    background_color="#EB0400",
    background_opacity=0.95,
)

# Effects that show a picture made from their settings.
PictureEffect = TextEffect | StickerEffect | InstantReplayEffect


def has_picture(effect: Effect) -> bool:
    if isinstance(effect, InstantReplayEffect):
        return effect.show_label
    return isinstance(effect, TextEffect | StickerEffect)


@dataclass
class PreparedEffectAssets:
    # Effect id -> file. Effects whose media was deleted are simply left out.
    images: dict[str, Path] = field(default_factory=dict)
    sounds: dict[str, Path] = field(default_factory=dict)


class EffectAssetPreparer:
    def __init__(self, fonts_dir: Path, media: MediaLibrary):
        self._text_boxes = TextBoxRenderer(fonts_dir)
        self._media = media

    def image_for(self, effect: PictureEffect, layout: VerticalLayout) -> Image.Image:
        """The picture shown by a text, sticker or replay effect, at its final size in the video."""
        if isinstance(effect, InstantReplayEffect):
            return self._text_boxes.render(REPLAY_LABEL_TEXT, REPLAY_LABEL_STYLE, layout.canvas_width)
        if isinstance(effect, TextEffect):
            style = TextBoxStyle(
                font_family=effect.font_family,
                font_size=effect.font_size,
                text_color=effect.text_color,
                show_background=effect.show_background,
                background_color=effect.background_color,
                background_opacity=effect.background_opacity,
            )
            return self._text_boxes.render(
                effect.text, style, round(layout.canvas_width * TEXT_MAXIMUM_WIDTH_RATIO)
            )
        sticker = Image.open(self._media.file_path(self._media.get(effect.media_id))).convert("RGBA")
        width = max(2, round(layout.canvas_width * effect.width_ratio))
        height = max(2, round(sticker.height * width / sticker.width))
        return sticker.resize((width, height), Image.Resampling.LANCZOS)

    def sound_path(self, media_id: str) -> Path | None:
        """The file of a sound of the media library, or ``None`` if it was deleted."""
        try:
            return self._media.file_path(self._media.get(media_id))
        except (MediaNotFoundError, FileNotFoundError):
            return None

    def prepare(self, effects: list[Effect], layout: VerticalLayout, work_dir: Path) -> PreparedEffectAssets:
        prepared = PreparedEffectAssets()
        for effect in effects:
            try:
                if has_picture(effect):
                    path = work_dir / f"effect_{effect.id}.png"
                    self.image_for(effect, layout).save(path)
                    prepared.images[effect.id] = path
                elif isinstance(effect, SoundEffect):
                    prepared.sounds[effect.id] = self._media.file_path(self._media.get(effect.media_id))
            except (MediaNotFoundError, FileNotFoundError):
                continue
        return prepared
