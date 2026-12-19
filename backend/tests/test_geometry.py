import pytest

from clipstwitch.domain.geometry import NormalizedRect, fit_aspect_ratio

SOURCE_16_9 = 16 / 9


def test_fit_aspect_ratio_keeps_center_and_reaches_target_ratio():
    rect = NormalizedRect(x=0, y=0, width=1, height=1)

    fitted = fit_aspect_ratio(rect, target_aspect_ratio=1.0, source_aspect_ratio=SOURCE_16_9)

    assert fitted.width * SOURCE_16_9 / fitted.height == pytest.approx(1.0)
    assert fitted.center_x == pytest.approx(0.5)
    assert fitted.height == pytest.approx(1.0)


def test_centered_rect_is_shifted_back_inside_the_frame():
    rect = NormalizedRect.centered(center_x=0.95, center_y=0.05, width=0.3, height=0.3)

    assert rect.x == pytest.approx(0.7)
    assert rect.y == pytest.approx(0.0)


def test_pixel_rect_has_even_dimensions_and_stays_inside_the_frame():
    pixels = NormalizedRect(x=0.9, y=0.9, width=0.333, height=0.333).to_pixels(1920, 1080)

    assert pixels.width % 2 == 0 and pixels.height % 2 == 0
    assert pixels.x + pixels.width <= 1920
    assert pixels.y + pixels.height <= 1080
