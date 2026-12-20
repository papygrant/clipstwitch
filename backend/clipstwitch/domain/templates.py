"""Layout templates: a saved set of settings that can be reused on later clips.

A template only holds the parts the user chose to save. Applying it changes those parts of a
project and leaves everything else (scene timing, effects, exports) as it is.
"""

from datetime import datetime

from pydantic import BaseModel, Field, model_validator

from .geometry import NormalizedRect, fit_aspect_ratio
from .layout import VerticalLayout, get_layout
from .project import (
    AudioSettings,
    BrandingStyle,
    EndScreen,
    ExtraCapture,
    FrameStyle,
    IntroText,
    Project,
    Scene,
    SceneLayout,
    new_id,
    utc_now,
)


class CropPlacement(BaseModel):
    """Where the cam, the game and the extra captures are taken from in the horizontal video."""

    layout: SceneLayout = SceneLayout.SPLIT
    cam_crop: NormalizedRect | None = None
    game_crop: NormalizedRect
    extra_captures: list[ExtraCapture] = Field(default_factory=list)

    @classmethod
    def of_scene(cls, scene: Scene) -> "CropPlacement":
        return cls(
            layout=scene.layout,
            cam_crop=scene.cam_crop,
            game_crop=scene.game_crop,
            extra_captures=scene.extra_captures,
        )


class TemplatePart(BaseModel):
    """Which parts of a project to save in a new template."""

    crop_placement: bool = True
    branding: bool = True
    frame: bool = True
    intro_text: bool = True
    end_screen: bool = True
    audio: bool = True


# The parts copied as they are from a template to a project (the crops need refitting).
COPIED_PARTS = ("branding", "frame", "intro_text", "end_screen", "audio")


class LayoutTemplate(BaseModel):
    id: str = Field(default_factory=new_id)
    name: str = Field(min_length=1, max_length=80)
    created_at: datetime = Field(default_factory=utc_now)
    layout_id: str
    # A part left empty was not saved: applying the template does not touch it.
    crop_placement: CropPlacement | None = None
    branding: BrandingStyle | None = None
    frame: FrameStyle | None = None
    intro_text: IntroText | None = None
    end_screen: EndScreen | None = None
    audio: AudioSettings | None = None

    @model_validator(mode="after")
    def _check_not_empty(self) -> "LayoutTemplate":
        saved_parts = [self.crop_placement, *(getattr(self, part) for part in COPIED_PARTS)]
        if all(part is None for part in saved_parts):
            raise ValueError("Un modèle doit contenir au moins un réglage.")
        return self


def template_from_project(
    project: Project, name: str, parts: TemplatePart, scene_id: str | None = None
) -> LayoutTemplate:
    """Capture the chosen parts of a project. Crops come from ``scene_id`` (default: first scene)."""
    reference_scene = next((scene for scene in project.scenes if scene.id == scene_id), None)
    reference_scene = reference_scene or (project.scenes[0] if project.scenes else None)
    return LayoutTemplate(
        name=name.strip(),
        layout_id=project.layout_id,
        crop_placement=CropPlacement.of_scene(reference_scene)
        if parts.crop_placement and reference_scene
        else None,
        **{part: getattr(project, part) if getattr(parts, part) else None for part in COPIED_PARTS},
    )


def apply_template(template: LayoutTemplate, project: Project) -> Project:
    """A copy of the project with the template's saved parts. Crops go to every scene."""
    changes: dict = {"updated_at": utc_now()}
    for part_name in COPIED_PARTS:
        part = getattr(template, part_name)
        if part is not None:
            changes[part_name] = part.model_copy(deep=True)
    if template.crop_placement is not None:
        layout = get_layout(template.layout_id)
        changes["layout_id"] = layout.id
        changes["scenes"] = [
            _place_crops(scene, template.crop_placement, layout, project.source.aspect_ratio)
            for scene in project.scenes
        ]
    return project.model_copy(update=changes)


def _place_crops(
    scene: Scene, placement: CropPlacement, layout: VerticalLayout, source_aspect_ratio: float
) -> Scene:
    """Apply the saved crops, refitted so they keep the right proportions on this video."""
    game_slot = layout.single_slot if placement.layout is SceneLayout.SINGLE else layout.game_slot
    cam_crop = (
        fit_aspect_ratio(placement.cam_crop, layout.cam_slot.aspect_ratio, source_aspect_ratio)
        if placement.cam_crop is not None
        else None
    )
    return scene.model_copy(
        update={
            "layout": placement.layout,
            "cam_crop": cam_crop,
            "game_crop": fit_aspect_ratio(placement.game_crop, game_slot.aspect_ratio, source_aspect_ratio),
            # Each scene gets its own copies, with their own ids.
            "extra_captures": [
                capture.model_copy(update={"id": new_id()}, deep=True) for capture in placement.extra_captures
            ],
        }
    )
