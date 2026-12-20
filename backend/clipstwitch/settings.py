"""Application configuration, overridable with CLIPSTWITCH_* environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from .runtime import (
    bundle_dir,
    bundled_tool,
    default_frontend_dist_dir,
    default_models_dir,
    default_workspace_dir,
    user_data_dir,
)


class Settings(BaseSettings):
    # Settings come from CLIPSTWITCH_* environment variables, then from a .env file
    # (next to the code, or in the user data folder for the installed application).
    model_config = SettingsConfigDict(
        env_prefix="CLIPSTWITCH_", env_file=(".env", user_data_dir() / "settings.env"), extra="ignore"
    )

    workspace_dir: Path = default_workspace_dir()
    assets_dir: Path = bundle_dir() / "assets"
    models_dir: Path = default_models_dir()
    # Built interface served by the backend; absent in development (Vite serves it).
    frontend_dist_dir: Path = default_frontend_dist_dir()

    ffmpeg_binary: str = bundled_tool("ffmpeg")
    ffprobe_binary: str = bundled_tool("ffprobe")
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
    def media_dir(self) -> Path:
        return self.workspace_dir / "media"

    @property
    def templates_file(self) -> Path:
        return self.workspace_dir / "templates.json"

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
