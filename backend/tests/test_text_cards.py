from clipstwitch.domain.layout import CLASSIC_LAYOUT
from clipstwitch.domain.project import EndScreen, IntroText
from clipstwitch.rendering.filter_graph import OverlayImage, OverlayInputs, build_filter_graph
from clipstwitch.rendering.text_card_renderer import TextCardRenderer
from clipstwitch.settings import Settings

from .test_filter_graph import FULL, SOURCE

RENDERER = TextCardRenderer(Settings().fonts_dir)


def test_intro_text_is_drawn_around_the_chosen_center():
    intro = IntroText(enabled=True, text="Salut", center_x=0.5, center_y=0.25, background_color="#FF0000")

    image = RENDERER.render(intro, CLASSIC_LAYOUT)

    assert image.getpixel((540, 480))[3] > 0  # around 25 % of the height
    assert image.getpixel((540, 1500))[3] == 0


def test_a_long_text_is_shrunk_to_stay_inside_the_video():
    intro = IntroText(enabled=True, text="Un titre beaucoup trop long pour tenir", font_size=200)

    image = RENDERER.render(intro, CLASSIC_LAYOUT)

    assert image.getpixel((5, int(0.62 * 1920)))[3] == 0  # left edge stays free


def test_disabled_or_empty_intro_draws_nothing():
    assert RENDERER.render(IntroText(enabled=False), CLASSIC_LAYOUT).getbbox() is None
    assert RENDERER.render(IntroText(enabled=True, text="  "), CLASSIC_LAYOUT).getbbox() is None


def test_intro_is_only_shown_at_the_start_and_faded_out():
    from clipstwitch.domain.project import Scene, SceneLayout

    scenes = [Scene(start_seconds=0, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL)]
    overlays = OverlayInputs(images=[OverlayImage("intro.png", end_seconds=3, fade_out_seconds=0.5)])

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, overlays).text

    assert "fade=t=out:st=2.500:d=0.500:alpha=1" in graph
    assert "enable='between(t,0.000,3.000)'" in graph


def test_end_screen_fades_in_over_the_last_seconds():
    from clipstwitch.domain.project import Scene, SceneLayout

    scenes = [Scene(start_seconds=0, end_seconds=10, layout=SceneLayout.SINGLE, game_crop=FULL)]
    overlays = OverlayInputs(images=[OverlayImage("end.png", start_seconds=7, fade_in_seconds=0.4)])

    graph = build_filter_graph(scenes, SOURCE, CLASSIC_LAYOUT, overlays).text

    assert "fade=t=in:st=7.000:d=0.400:alpha=1" in graph
    assert f"enable='between(t,7.000,{SOURCE.duration_seconds:.3f})'" in graph


def test_end_screen_is_drawn_with_its_default_call_to_action():
    image = RENDERER.render(EndScreen(enabled=True), CLASSIC_LAYOUT)

    assert image.getpixel((540, 960))[3] > 0
