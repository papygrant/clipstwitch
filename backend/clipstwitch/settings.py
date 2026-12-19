"""Application configuration, overridable with CLIPSTWITCH_* environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CLIPSTWITCH_", env_file=".env", extra="ignore")

    workspace_dir: Path = BACKEND_ROOT.parent / "workspace"
    assets_dir: Path = BACKEND_ROOT / "assets"
    models_dir: Path = BACKEND_ROOT / "models"

    ffmpeg_binary: str = "ffmpeg"
    ffprobe_binary: str = "ffprobe"
    # Hardware video encoder: "h264_nvenc" on NVIDIA GPUs, "libx264" everywhere else.
    video_encoder: str = "h264_nvenc"

    # Whisper model size: tiny, base, small, medium, large-v3, large-v3-turbo...
    whisper_model: str = "large-v3-turbo"
    whisper_device: str = "auto"  # "cuda", "cpu" or "auto"
    whisper_language: str | None = "fr"

    frontend_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def projects_dir(self) -> Path:
        return self.workspace_dir / "projects"

    @property
    def preferences_file(self) -> Path:
        return self.workspace_dir / "preferences.json"

    @property
    def user_frames_dir(self) -> Path:
        return self.workspace_dir / "frames"

    @property
    def builtin_frames_dir(self) -> Path:
        return self.assets_dir / "frames"

    @property
    def fonts_dir(self) -> Path:
        return self.assets_dir / "fonts"


@lru_cache
def get_settings() -> Settings:
    return Settings()
