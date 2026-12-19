"""The frames the user can pick: built-in ones (assets/frames) and their own uploads.

Uploaded frames are stored in workspace/frames/, described by workspace/frames/frames.json.
"""

import io
import threading
from pathlib import Path

from PIL import Image, UnidentifiedImageError
from pydantic import TypeAdapter

from ..domain.frames import BUILTIN_FRAMES, FramePreset, SliceInsets
from ..domain.project import new_id

MAXIMUM_FRAME_SIDE = 4096
_FRAME_LIST = TypeAdapter(list[FramePreset])


class InvalidFrameError(ValueError):
    pass


class FrameLibrary:
    INDEX_FILENAME = "frames.json"

    def __init__(self, builtin_dir: Path, user_dir: Path):
        self._builtin_dir = builtin_dir
        self._user_dir = user_dir
        self._lock = threading.Lock()

    def list_frames(self) -> list[FramePreset]:
        return [*BUILTIN_FRAMES, *self._user_frames()]

    def find(self, frame_id: str) -> FramePreset | None:
        return next((frame for frame in self.list_frames() if frame.id == frame_id), None)

    def image_path(self, frame: FramePreset) -> Path:
        return (self._builtin_dir if frame.builtin else self._user_dir) / frame.filename

    def add(self, label: str, png_bytes: bytes) -> FramePreset:
        """Store an uploaded frame. It must be an image with transparency (the video shows through)."""
        image = _read_frame_image(png_bytes)
        frame_id = new_id()
        frame = FramePreset(
            id=frame_id,
            label=label.strip() or "Mon cadre",
            filename=f"{frame_id}.png",
            insets=SliceInsets.estimated_for(*image.size),
            builtin=False,
        )
        with self._lock:
            self._user_dir.mkdir(parents=True, exist_ok=True)
            image.save(self._user_dir / frame.filename)
            self._write_user_frames([*self._user_frames(), frame])
        return frame

    def remove(self, frame_id: str) -> None:
        with self._lock:
            frames = self._user_frames()
            removed = next((frame for frame in frames if frame.id == frame_id), None)
            if removed is None:
                raise FileNotFoundError(f"Cadre introuvable ou non supprimable : {frame_id}")
            (self._user_dir / removed.filename).unlink(missing_ok=True)
            self._write_user_frames([frame for frame in frames if frame.id != frame_id])

    def _user_frames(self) -> list[FramePreset]:
        index = self._user_dir / self.INDEX_FILENAME
        if not index.is_file():
            return []
        return _FRAME_LIST.validate_json(index.read_bytes())

    def _write_user_frames(self, frames: list[FramePreset]) -> None:
        (self._user_dir / self.INDEX_FILENAME).write_bytes(_FRAME_LIST.dump_json(frames, indent=2))


def _read_frame_image(png_bytes: bytes) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(png_bytes))
        image.load()
    except (UnidentifiedImageError, OSError) as error:
        raise InvalidFrameError("Ce fichier n'est pas une image lisible.") from error
    if max(image.size) > MAXIMUM_FRAME_SIDE:
        raise InvalidFrameError(f"Image trop grande (maximum {MAXIMUM_FRAME_SIDE} px de côté).")
    image = image.convert("RGBA")
    if image.getextrema()[3][0] == 255:
        raise InvalidFrameError("Le cadre doit avoir un centre transparent (image PNG avec transparence).")
    return image
