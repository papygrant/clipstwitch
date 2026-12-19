"""Downloads a clip from its web link (Twitch clip, VOD, YouTube...) with yt-dlp."""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .file_names import safe_file_stem, unique_path

ProgressCallback = Callable[[float, str], None]


class ClipDownloadError(RuntimeError):
    pass


@dataclass(frozen=True)
class DownloadedClip:
    path: Path
    title: str


class ClipDownloader(Protocol):
    def download(
        self, url: str, destination_dir: Path, report_progress: ProgressCallback
    ) -> DownloadedClip: ...


class YtDlpClipDownloader:
    """Keeps the best quality available (Twitch clips are usually 1080p60 MP4)."""

    def download(self, url: str, destination_dir: Path, report_progress: ProgressCallback) -> DownloadedClip:
        try:
            import yt_dlp
        except ImportError as error:
            raise ClipDownloadError("yt-dlp n'est pas installé : pip install yt-dlp") from error

        report_progress(0.02, "Lecture des informations du clip")
        with yt_dlp.YoutubeDL({"quiet": True, "noplaylist": True}) as probe:
            try:
                info = probe.extract_info(url, download=False)
            except yt_dlp.utils.DownloadError as error:
                raise ClipDownloadError(f"Lien illisible : {error}") from error

        title = info.get("title") or info.get("id") or "clip"
        destination_dir.mkdir(parents=True, exist_ok=True)
        target = unique_path(destination_dir, safe_file_stem(title), ".mp4")

        def on_progress(status: dict) -> None:
            total = status.get("total_bytes") or status.get("total_bytes_estimate")
            if status.get("status") == "downloading" and total:
                report_progress(
                    0.05 + 0.9 * status.get("downloaded_bytes", 0) / total, "Téléchargement du clip"
                )

        options = {
            "quiet": True,
            "noplaylist": True,
            "format": "bv*+ba/b",
            "merge_output_format": "mp4",
            "outtmpl": str(target.with_suffix(".%(ext)s")),
            "progress_hooks": [on_progress],
        }
        with yt_dlp.YoutubeDL(options) as downloader:
            try:
                downloader.download([url])
            except yt_dlp.utils.DownloadError as error:
                raise ClipDownloadError(f"Téléchargement impossible : {error}") from error
        if not target.is_file():
            raise ClipDownloadError("Le clip téléchargé est introuvable.")
        return DownloadedClip(path=target, title=title)
