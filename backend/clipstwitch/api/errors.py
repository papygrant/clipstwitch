"""Translates domain errors into HTTP responses with a readable French message."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from ..media.probe import MediaProbeError
from ..storage.media_library import MediaNotFoundError
from ..storage.project_repository import ProjectNotFoundError
from ..storage.template_repository import TemplateNotFoundError


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ProjectNotFoundError)
    async def project_not_found(_: Request, error: ProjectNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(MediaNotFoundError)
    async def media_not_found(_: Request, error: MediaNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(TemplateNotFoundError)
    async def template_not_found(_: Request, error: TemplateNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(error)})

    @app.exception_handler(FileNotFoundError)
    async def file_not_found(_: Request, error: FileNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": f"Fichier introuvable : {error}"})

    @app.exception_handler(MediaProbeError)
    async def unreadable_media(_: Request, error: MediaProbeError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})

    @app.exception_handler(ValueError)
    async def invalid_value(_: Request, error: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(error)})
