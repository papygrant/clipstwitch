"""User preferences that apply to every project."""

from pathlib import Path

from pydantic import BaseModel

DEFAULT_VIDEOS_DIR = Path.home() / "Videos" / "ClipsTwitch"


class StoragePreferences(BaseModel):
    # Where imported horizontal clips are saved.
    sources_dir: Path = DEFAULT_VIDEOS_DIR / "Horizontaux"
    # Where exported vertical videos are saved.
    exports_dir: Path = DEFAULT_VIDEOS_DIR / "Verticaux"
