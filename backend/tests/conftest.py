import shutil
import subprocess
from pathlib import Path

import pytest

requires_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg n'est pas installé")


@pytest.fixture(scope="session")
def moving_square_video(tmp_path_factory) -> Path:
    """4 s, 640x360: a white square (our fake "face") moves from the bottom left to the top right at 2 s."""
    if shutil.which("ffmpeg") is None:
        pytest.skip("FFmpeg n'est pas installé")
    video_path = tmp_path_factory.mktemp("media") / "moving_square.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x202020:size=640x360:rate=25:duration=4",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=300:duration=4",
            "-vf",
            "drawbox=x=40:y=260:w=40:h=40:color=white:t=fill:enable='lt(t,2)',"
            "drawbox=x=540:y=30:w=40:h=40:color=white:t=fill:enable='gte(t,2)'",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-shortest",
            str(video_path),
        ],
        check=True,
    )
    return video_path
