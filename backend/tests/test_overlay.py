import io

import pytest
from PIL import Image

from clipstwitch.domain.frames import FramePreset, SliceInsets
from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import BrandingStyle, FrameStyle
from clipstwitch.rendering.overlay_composer import OverlayComposer, nine_slice
from clipstwitch.settings import Settings
from clipstwitch.storage.frame_library import FrameLibrary, InvalidFrameError

SETTINGS = Settings()


def png_bytes(image: Image.Image) -> bytes:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def bordered_frame(width: int = 100, height: int = 80, border: int = 4) -> Image.Image:
    frame = Image.new("RGBA", (width, height), (255, 120, 0, 255))
    frame.paste((0, 0, 0, 0), (border, border, width - border, height - border))
    return frame


@pytest.fixture
def library(tmp_path) -> FrameLibrary:
    return FrameLibrary(SETTINGS.builtin_frames_dir, tmp_path / "frames")


def test_nine_slice_keeps_corners_and_leaves_the_middle_transparent():
    preset = FramePreset(
        id="f", label="f", filename="f.png", insets=SliceInsets(left=10, top=10, right=10, bottom=10)
    )

    stretched = nine_slice(bordered_frame(), preset, (1080, 1920))

    assert stretched.size == (1080, 1920)
    assert stretched.getpixel((540, 960))[3] == 0  # the video shows through
    assert stretched.getpixel((2, 2))[3] == 255
    assert stretched.getpixel((1077, 1917))[3] == 255


def test_overlay_draws_the_band_and_the_frame(library):
    composer = OverlayComposer(SETTINGS.fonts_dir, library)

    overlay = composer.compose(BrandingStyle(), FrameStyle(enabled=True), CLASSIC_LAYOUT)

    band_center = (540, CLASSIC_LAYOUT.banner_slot.y + CLASSIC_LAYOUT.banner_slot.height // 2)
    assert overlay.size == (1080, 1920)
    assert overlay.getpixel(band_center)[3] == 255
    assert overlay.getpixel((540, 1300))[3] == 0  # middle of the game stays visible
    assert overlay.getpixel((4, 1300))[3] > 0  # frame on the left edge


def test_a_disabled_frame_and_band_give_an_empty_overlay(library):
    composer = OverlayComposer(SETTINGS.fonts_dir, library)

    assert composer.is_empty(BrandingStyle(enabled=False), FrameStyle(enabled=False))


def test_uploaded_frames_are_listed_and_removable(library):
    frame = library.add("Mon cadre", png_bytes(bordered_frame()))

    assert library.find(frame.id) == frame
    assert library.image_path(frame).is_file()
    library.remove(frame.id)
    assert library.find(frame.id) is None


def test_an_opaque_image_is_refused_as_a_frame(library):
    with pytest.raises(InvalidFrameError):
        library.add("plein", png_bytes(Image.new("RGB", (100, 80), "red")))


def test_builtin_frames_cannot_be_removed(library):
    with pytest.raises(FileNotFoundError):
        library.remove("papy_orange")
