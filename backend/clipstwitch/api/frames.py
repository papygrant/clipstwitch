"""HTTP routes for the decorative frames: list, preview image, upload and removal."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import FileResponse, Response

from ..container import Container
from ..domain.frames import FramePreset
from .dependencies import get_container

router = APIRouter(prefix="/api/frames", tags=["frames"])

ContainerDependency = Annotated[Container, Depends(get_container)]


@router.get("")
def list_frames(container: ContainerDependency) -> list[FramePreset]:
    return container.frames.list_frames()


@router.get("/{frame_id}/image.png")
def get_frame_image(frame_id: str, container: ContainerDependency) -> FileResponse:
    frame = container.frames.find(frame_id)
    if frame is None:
        raise FileNotFoundError(frame_id)
    return FileResponse(container.frames.image_path(frame), media_type="image/png")


@router.post("", status_code=201)
def upload_frame(
    image: UploadFile, container: ContainerDependency, label: Annotated[str, Form()] = ""
) -> FramePreset:
    return container.frames.add(label or (image.filename or ""), image.file.read())


@router.delete("/{frame_id}", status_code=204)
def delete_frame(frame_id: str, container: ContainerDependency) -> Response:
    container.frames.remove(frame_id)
    return Response(status_code=204)
