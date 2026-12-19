"""Read the technical properties of a video file with ffprobe."""

import json
import subprocess
from fractions import Fraction
from pathlib import Path

from ..domain.project import SourceVideo


class MediaProbeError(RuntimeError):
    pass


def probe_video(video_path: Path, ffprobe_binary: str = "ffprobe") -> SourceVideo:
    command = [
        ffprobe_binary,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(video_path),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, check=False)
    if completed.returncode != 0:
        raise MediaProbeError(f"Vidéo illisible : {completed.stderr.strip()}")
    metadata = json.loads(completed.stdout)
    return _source_video_from_metadata(video_path.name, metadata)


def _source_video_from_metadata(filename: str, metadata: dict) -> SourceVideo:
    streams = metadata.get("streams", [])
    video_stream = next((stream for stream in streams if stream.get("codec_type") == "video"), None)
    if video_stream is None:
        raise MediaProbeError("Le fichier ne contient pas de piste vidéo.")
    duration = float(metadata.get("format", {}).get("duration") or video_stream.get("duration") or 0)
    if duration <= 0:
        raise MediaProbeError("Impossible de lire la durée de la vidéo.")
    return SourceVideo(
        filename=filename,
        duration_seconds=duration,
        width=int(video_stream["width"]),
        height=int(video_stream["height"]),
        frame_rate=float(Fraction(video_stream.get("avg_frame_rate") or "30/1") or 30),
        has_audio=any(stream.get("codec_type") == "audio" for stream in streams),
    )
