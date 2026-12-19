"""FFmpeg arguments for each supported video encoder."""

VIDEO_ENCODER_ARGUMENTS: dict[str, list[str]] = {
    # NVIDIA GPU (RTX): fast, constant quality.
    "h264_nvenc": ["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "19", "-b:v", "0"],
    # CPU, available in every FFmpeg build.
    "libx264": ["-c:v", "libx264", "-preset", "medium", "-crf", "18"],
}
FALLBACK_VIDEO_ENCODER = "libx264"


def encoder_arguments(encoder: str) -> list[str]:
    return VIDEO_ENCODER_ARGUMENTS.get(encoder, VIDEO_ENCODER_ARGUMENTS[FALLBACK_VIDEO_ENCODER])
