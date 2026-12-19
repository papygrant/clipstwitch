"""Runs FFmpeg and turns its ``-progress`` output into a 0..1 progress value."""

import subprocess
import threading
from collections import deque
from collections.abc import Callable
from pathlib import Path


class FfmpegError(RuntimeError):
    pass


def run_ffmpeg(
    arguments: list[str],
    working_dir: Path,
    expected_duration_seconds: float,
    on_progress: Callable[[float], None],
    ffmpeg_binary: str = "ffmpeg",
) -> None:
    command = [ffmpeg_binary, "-hide_banner", "-y", "-nostats", "-progress", "pipe:1", *arguments]
    process = subprocess.Popen(
        command,
        cwd=working_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stderr_tail: deque[str] = deque(maxlen=30)
    stderr_reader = _drain_stderr_in_background(process, stderr_tail)
    assert process.stdout is not None
    for line in process.stdout:
        key, _, value = line.strip().partition("=")
        if key == "out_time_us" and value.isdigit() and expected_duration_seconds > 0:
            on_progress(min(int(value) / 1_000_000 / expected_duration_seconds, 1.0))
    return_code = process.wait()
    stderr_reader.join(timeout=5)
    if return_code != 0:
        raise FfmpegError("FFmpeg a échoué :\n" + "".join(stderr_tail))


def _drain_stderr_in_background(process: subprocess.Popen, stderr_tail: deque[str]) -> threading.Thread:
    """Read stderr on a thread so FFmpeg never blocks on a full pipe."""

    def drain() -> None:
        assert process.stderr is not None
        for line in process.stderr:
            stderr_tail.append(line)

    reader = threading.Thread(target=drain, daemon=True)
    reader.start()
    return reader
