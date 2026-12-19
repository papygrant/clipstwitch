"""Speech-to-text interface. Implementations return timed words; cues are built separately."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

ProgressCallback = Callable[[float, str], None]


@dataclass(frozen=True)
class TranscribedWord:
    start_seconds: float
    end_seconds: float
    text: str


class Transcriber(Protocol):
    def transcribe(self, media_path: Path, report_progress: ProgressCallback) -> list[TranscribedWord]: ...
