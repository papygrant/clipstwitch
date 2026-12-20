"""HTTP routes for the user's stickers and sounds: list, file, upload and removal."""

from typing import Annotated

from fastapi import APIRouter, Depends, Form, UploadFile
from fastapi.responses import FileResponse, Response

from ..domain.media import MediaAsset, MediaKind
from ..storage.media_library import MediaLibrary
from .dependencies import get_media_library

router = APIRouter(prefix="/api/media", tags=["media"])

MediaLibraryDependency = Annotated[MediaLibrary, Depends(get_media_library)]


@router.get("")
def list_media(library: MediaLibraryDependency, kind: MediaKind | None = None) -> list[MediaAsset]:
    return library.list_media(kind)


@router.get("/{media_id}/file")
def get_media_file(media_id: str, library: MediaLibraryDependency) -> FileResponse:
    return FileResponse(library.file_path(library.get(media_id)))


@router.post("", status_code=201)
def upload_media(
    file: UploadFile, library: MediaLibraryDependency, label: Annotated[str, Form()] = ""
) -> MediaAsset:
    return library.add(label, file.filename or "", file.file.read())


@router.delete("/{media_id}", status_code=204)
def delete_media(media_id: str, library: MediaLibraryDependency) -> Response:
    library.remove(media_id)
    return Response(status_code=204)
