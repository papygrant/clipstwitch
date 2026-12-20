"""HTTP routes for projects. Each route only translates HTTP to a ProjectService call."""

import io
from typing import Annotated

from fastapi import APIRouter, Depends, UploadFile
from fastapi.responses import FileResponse, Response
from PIL import Image
from pydantic import BaseModel, HttpUrl

from ..container import Container
from ..domain.effects import StickerEffect, TextEffect
from ..domain.layout import get_layout
from ..domain.project import Project, ProjectEdit
from ..jobs.job_manager import Job
from ..services.project_service import ProjectService
from .dependencies import get_container, get_project_service

router = APIRouter(prefix="/api/projects", tags=["projects"])

Service = Annotated[ProjectService, Depends(get_project_service)]


class UrlImportRequest(BaseModel):
    url: HttpUrl


@router.get("")
def list_projects(service: Service) -> list[Project]:
    return service.list_projects()


@router.post("", status_code=201)
def create_project(video: UploadFile, service: Service) -> Project:
    return service.create_from_upload(video.filename or "clip.mp4", video.file)


@router.post("/import-url", status_code=202)
def import_from_url(request: UrlImportRequest, service: Service) -> Job:
    return service.start_import_from_url(str(request.url))


@router.get("/{project_id}")
def get_project(project_id: str, service: Service) -> Project:
    return service.get_project(project_id)


@router.patch("/{project_id}")
def update_project(project_id: str, edit: ProjectEdit, service: Service) -> Project:
    return service.update_project(project_id, edit)


@router.delete("/{project_id}", status_code=204)
def delete_project(project_id: str, service: Service) -> Response:
    service.delete_project(project_id)
    return Response(status_code=204)


@router.get("/{project_id}/source")
def get_source_video(project_id: str, service: Service) -> FileResponse:
    return FileResponse(service.source_path(project_id))


@router.get("/{project_id}/overlay.png")
def get_overlay(project_id: str, container: Annotated[Container, Depends(get_container)]) -> Response:
    """The banner and frame drawn over the video, exactly as in the export."""
    project = container.projects.get_project(project_id)
    overlay = container.overlay_composer.compose(
        project.branding, project.frame, get_layout(project.layout_id)
    )
    return _png_response(overlay)


@router.get("/{project_id}/intro.png")
def get_intro_text(project_id: str, container: Annotated[Container, Depends(get_container)]) -> Response:
    """The intro text drawn over the first seconds, exactly as in the export."""
    project = container.projects.get_project(project_id)
    image = container.intro_text_renderer.render(project.intro_text, get_layout(project.layout_id))
    return _png_response(image)


@router.get("/{project_id}/effects/{effect_id}/image.png")
def get_effect_image(
    project_id: str, effect_id: str, container: Annotated[Container, Depends(get_container)]
) -> Response:
    """The picture of a text or sticker effect, at its size in the video (for the preview)."""
    project = container.projects.get_project(project_id)
    effect = next((effect for effect in project.effects if effect.id == effect_id), None)
    if not isinstance(effect, TextEffect | StickerEffect):
        raise FileNotFoundError(f"Effet sans image : {effect_id}")
    return _png_response(container.effect_assets.image_for(effect, get_layout(project.layout_id)))


@router.get("/{project_id}/jobs")
def list_project_jobs(project_id: str, container: Annotated[Container, Depends(get_container)]) -> list[Job]:
    return container.jobs.list_for_project(project_id)


@router.post("/{project_id}/analysis", status_code=202)
def start_analysis(project_id: str, service: Service) -> Job:
    return service.start_analysis(project_id)


@router.post("/{project_id}/transcription", status_code=202)
def start_transcription(project_id: str, service: Service) -> Job:
    return service.start_transcription(project_id)


@router.post("/{project_id}/renders", status_code=202)
def start_render(project_id: str, service: Service) -> Job:
    return service.start_render(project_id)


@router.get("/{project_id}/exports/{export_id}")
def download_export(project_id: str, export_id: str, service: Service) -> FileResponse:
    export_path = service.export_path(project_id, export_id)
    return FileResponse(export_path, media_type="video/mp4", filename=export_path.name)


def _png_response(image: Image.Image) -> Response:
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return Response(content=buffer.getvalue(), media_type="image/png", headers={"Cache-Control": "no-store"})
