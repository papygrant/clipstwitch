"""HTTP routes for the user preferences (where videos are saved)."""

from typing import Annotated

from fastapi import APIRouter, Depends

from ..container import Container
from ..domain.preferences import StoragePreferences
from .dependencies import get_container

router = APIRouter(prefix="/api/preferences", tags=["preferences"])

ContainerDependency = Annotated[Container, Depends(get_container)]


@router.get("")
def get_preferences(container: ContainerDependency) -> StoragePreferences:
    return container.preferences.get()


@router.put("")
def update_preferences(preferences: StoragePreferences, container: ContainerDependency) -> StoragePreferences:
    return container.preferences.update(preferences)
