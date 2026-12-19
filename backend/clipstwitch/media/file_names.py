"""Helpers to name the video files written in the user's folders."""

from pathlib import Path

_FORBIDDEN_CHARACTERS = set('<>:"/\\|?*')


def safe_file_stem(name: str, fallback: str = "clip") -> str:
    """A file name stem valid on Windows, macOS and Linux."""
    cleaned = "".join(
        "_" if character in _FORBIDDEN_CHARACTERS or ord(character) < 32 else character for character in name
    )
    return cleaned.strip(" ._")[:80] or fallback


def unique_path(directory: Path, stem: str, extension: str) -> Path:
    """``directory/stem.ext``, or ``stem (2).ext``, ``stem (3).ext``... if it already exists."""
    candidate = directory / f"{stem}{extension}"
    counter = 2
    while candidate.exists():
        candidate = directory / f"{stem} ({counter}){extension}"
        counter += 1
    return candidate
