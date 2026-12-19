"""HTTP routes exposing the layout presets and the platforms' safe zones to the interface."""

from fastapi import APIRouter

from ..domain.layout import LAYOUT_PRESETS, PLATFORM_SAFE_ZONES, SafeZone, VerticalLayout

router = APIRouter(prefix="/api/layouts", tags=["layouts"])


@router.get("")
def list_layouts() -> list[VerticalLayout]:
    return list(LAYOUT_PRESETS.values())


@router.get("/safe-zones")
def list_safe_zones() -> list[SafeZone]:
    return PLATFORM_SAFE_ZONES
