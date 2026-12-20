"""Stores the stickers and sounds imported by the user in workspace/media/.

The list is kept in workspace/media/media.json; each file is renamed after its id.
"""

import io
import json
import subprocess
import threading
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pydantic import TypeAdapter

from ..domain.media import MediaAsset, MediaKind
from ..domain.project_ids import new_id

MAXIMUM_IMAGE_SIDE = 4096
MAXIMUM_SOUND_SECONDS = 120
SOUND_EXTENSIONS = {".mp3", ".wav", ".ogg", ".m4a", ".aac", ".flac"}
_MEDIA_LIST = TypeAdapter(list[MediaAsset])


class InvalidMediaError(ValueError):
    pass


class MediaNotFoundError(LookupError):
    def __init__(self, media_id: str):
        super().__init__(f"Média introuvable : {media_id}")


class MediaLibrary:
    INDEX_FILENAME = "media.json"

    def __init__(self, media_dir: Path, ffprobe_binary: str = "ffprobe"):
        self._media_dir = media_dir
        self._ffprobe_binary = ffprobe_binary
        self._lock = threading.Lock()

    def list_media(self, kind: MediaKind | None = None) -> list[MediaAsset]:
        index = self._media_dir / self.INDEX_FILENAME
        assets = _MEDIA_LIST.validate_json(index.read_bytes()) if index.is_file() else []
        return [asset for asset in assets if kind is None or asset.kind is kind]

    def get(self, media_id: str) -> MediaAsset:
        asset = next((asset for asset in self.list_media() if asset.id == media_id), None)
        if asset is None:
            raise MediaNotFoundError(media_id)
        return asset

    def file_path(self, asset: MediaAsset) -> Path:
        return self._media_dir / asset.filename

    def add(self, label: str, original_filename: str, content: bytes) -> MediaAsset:
        """Store an image (PNG, JPG, WebP...) or a sound (MP3, WAV...), checked before saving."""
        media_id = new_id()
        extension = Path(original_filename).suffix.lower()
        label = label.strip() or Path(original_filename).stem or "Média"
        self._media_dir.mkdir(parents=True, exist_ok=True)
        if extension in SOUND_EXTENSIONS:
            path = self._media_dir / f"{media_id}{extension}"
            path.write_bytes(content)
            try:
                duration = self._sound_duration(path)
            except InvalidMediaError:
                path.unlink(missing_ok=True)
                raise
            asset = MediaAsset(
                id=media_id, label=label, kind=MediaKind.SOUND, filename=path.name, duration_seconds=duration
            )
        else:
            image = _read_image(content)
            asset = MediaAsset(
                id=media_id,
                label=label,
                kind=MediaKind.IMAGE,
                filename=f"{media_id}.png",
                width=image.width,
                height=image.height,
            )
            image.save(self._media_dir / asset.filename)
        with self._lock:
            self._write([*self.list_media(), asset])
        return asset

    def remove(self, media_id: str) -> None:
        with self._lock:
            asset = self.get(media_id)
            self.file_path(asset).unlink(missing_ok=True)
            self._write([existing for existing in self.list_media() if existing.id != media_id])

    def _write(self, assets: list[MediaAsset]) -> None:
        (self._media_dir / self.INDEX_FILENAME).write_bytes(_MEDIA_LIST.dump_json(assets, indent=2))

    def _sound_duration(self, path: Path) -> float:
        command = [self._ffprobe_binary, "-v", "error", "-print_format", "json", "-show_format", str(path)]
        completed = subprocess.run(command, capture_output=True, text=True, check=False)
        try:
            duration = float(json.loads(completed.stdout)["format"]["duration"])
        except (KeyError, ValueError, json.JSONDecodeError) as error:
            raise InvalidMediaError("Ce fichier son est illisible.") from error
        if duration > MAXIMUM_SOUND_SECONDS:
            raise InvalidMediaError(f"Son trop long (maximum {MAXIMUM_SOUND_SECONDS} secondes).")
        return duration


def _read_image(content: bytes) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(content))
        image.load()
    except (UnidentifiedImageError, OSError) as error:
        raise InvalidMediaError(
            "Format non reconnu : importe une image (PNG, JPG…) ou un son (MP3, WAV…)."
        ) from error
    if max(image.size) > MAXIMUM_IMAGE_SIDE:
        raise InvalidMediaError(f"Image trop grande (maximum {MAXIMUM_IMAGE_SIDE} px de côté).")
    return image.convert("RGBA")
