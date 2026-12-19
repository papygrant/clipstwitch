"""FastAPI dependencies: give each route the service it needs, nothing more."""

from fastapi import Request

from ..container import Container
from ..services.project_service import ProjectService


def get_container(request: Request) -> Container:
    return request.app.state.container


def get_project_service(request: Request) -> ProjectService:
    return get_container(request).projects
