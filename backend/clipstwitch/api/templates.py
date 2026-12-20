"""HTTP routes for layout templates: list, save from a project, rename, delete, apply."""

from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from pydantic import BaseModel, Field

from ..domain.project import Project
from ..domain.templates import LayoutTemplate, TemplatePart
from ..services.template_service import TemplateService
from .dependencies import get_template_service

router = APIRouter(prefix="/api/templates", tags=["templates"])

TemplateServiceDependency = Annotated[TemplateService, Depends(get_template_service)]


class TemplateCreation(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    project_id: str
    # The scene whose cam and game crops are saved (default: the first scene).
    scene_id: str | None = None
    parts: TemplatePart = Field(default_factory=TemplatePart)


class TemplateRenaming(BaseModel):
    name: str = Field(min_length=1, max_length=80)


class TemplateApplication(BaseModel):
    project_id: str


@router.get("")
def list_templates(service: TemplateServiceDependency) -> list[LayoutTemplate]:
    return service.list_templates()


@router.post("", status_code=201)
def create_template(creation: TemplateCreation, service: TemplateServiceDependency) -> LayoutTemplate:
    return service.create_from_project(creation.project_id, creation.name, creation.parts, creation.scene_id)


@router.patch("/{template_id}")
def rename_template(
    template_id: str, renaming: TemplateRenaming, service: TemplateServiceDependency
) -> LayoutTemplate:
    return service.rename(template_id, renaming.name)


@router.delete("/{template_id}", status_code=204)
def delete_template(template_id: str, service: TemplateServiceDependency) -> Response:
    service.delete(template_id)
    return Response(status_code=204)


@router.post("/{template_id}/applications")
def apply_template(
    template_id: str, application: TemplateApplication, service: TemplateServiceDependency
) -> Project:
    """Apply the template to a project and return the updated project."""
    return service.apply_to_project(template_id, application.project_id)
