from pathlib import Path

import pytest

from clipstwitch.domain.geometry import NormalizedRect
from clipstwitch.domain.project import BrandingStyle, Project, Scene, SceneLayout, SourceVideo
from clipstwitch.domain.slot_placement import SlotAlignment
from clipstwitch.domain.templates import LayoutTemplate, TemplatePart, apply_template, template_from_project

WIDE_VIDEO = SourceVideo(
    filename="clip.mp4", duration_seconds=20, width=1920, height=1080, frame_rate=60, has_audio=True
)


def make_project(**changes) -> Project:
    scenes = [
        Scene(
            start_seconds=0,
            end_seconds=10,
            cam_crop=NormalizedRect(x=0.7, y=0.05, width=0.25, height=0.3),
            game_crop=NormalizedRect(x=0.2, y=0, width=0.6, height=1),
        ),
        Scene(
            start_seconds=10,
            end_seconds=20,
            layout=SceneLayout.SINGLE,
            game_crop=NormalizedRect(x=0.3, y=0, width=0.3, height=1),
        ),
    ]
    defaults = {"name": "clip", "source": WIDE_VIDEO, "source_path": Path("clip.mp4"), "scenes": scenes}
    return Project(**{**defaults, **changes})


def test_a_template_keeps_only_the_chosen_parts():
    project = make_project(branding=BrandingStyle(channel_name="papy_grant"))
    template = template_from_project(project, "  Ma scène ", TemplatePart(intro_text=False, frame=False))

    assert template.name == "Ma scène"
    assert template.branding.channel_name == "papy_grant"
    assert template.intro_text is None and template.frame is None
    assert template.crop_placement.cam_crop == project.scenes[0].cam_crop


def test_crops_come_from_the_chosen_scene():
    project = make_project()
    template = template_from_project(project, "Plein cadre", TemplatePart(), scene_id=project.scenes[1].id)

    assert template.crop_placement.layout is SceneLayout.SINGLE
    assert template.crop_placement.cam_crop is None


def test_applying_a_template_changes_only_its_parts_and_keeps_scene_timing():
    source = make_project(branding=BrandingStyle(channel_name="papy_grant"))
    template = template_from_project(source, "Modèle", TemplatePart(branding=False))
    target = make_project(branding=BrandingStyle(channel_name="inchangé"))

    result = apply_template(template, target)

    assert result.branding.channel_name == "inchangé"
    assert [(scene.start_seconds, scene.end_seconds) for scene in result.scenes] == [(0, 10), (10, 20)]
    assert all(scene.layout is SceneLayout.SPLIT for scene in result.scenes)
    assert result.scenes[1].cam_crop.center_x == pytest.approx(source.scenes[0].cam_crop.center_x)


def test_crops_and_their_place_in_the_slots_are_applied_as_saved():
    source = make_project()
    shifted = source.scenes[0].model_copy(update={"game_alignment": SlotAlignment(x=0, y=1)})
    template = template_from_project(
        source.model_copy(update={"scenes": [shifted]}), "Modèle", TemplatePart()
    )
    square_video = WIDE_VIDEO.model_copy(update={"width": 1080, "height": 1080})

    result = apply_template(template, make_project(source=square_video))

    assert result.scenes[0].cam_crop == source.scenes[0].cam_crop
    assert result.scenes[0].game_alignment == SlotAlignment(x=0, y=1)


def test_an_empty_template_is_refused():
    with pytest.raises(ValueError):
        LayoutTemplate(name="vide", layout_id="classic")


def test_extra_captures_end_screen_and_sound_travel_with_a_template():
    from clipstwitch.domain.project import AudioSettings, EndScreen, ExtraCapture

    source = make_project(
        end_screen=EndScreen(enabled=True, text="À ce soir !"),
        audio=AudioSettings(music_media_id="music", music_volume=0.4),
    )
    capture = ExtraCapture(source_crop=NormalizedRect(x=0.8, y=0, width=0.2, height=0.2), center_y=0.3)
    source.scenes[0] = source.scenes[0].model_copy(update={"extra_captures": [capture]})
    template = template_from_project(source, "Avec score", TemplatePart())

    result = apply_template(template, make_project())

    assert result.end_screen.text == "À ce soir !"
    assert result.audio.music_media_id == "music"
    copies = [scene.extra_captures[0] for scene in result.scenes]
    assert all(copy.source_crop == capture.source_crop for copy in copies)
    assert len({copy.id for copy in copies} | {capture.id}) == 3  # every scene gets its own copy
