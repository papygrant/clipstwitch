"""Where things are, depending on how the tool runs.

- From the source code (development): everything lives next to the repository.
- As the installed Windows application (PyInstaller bundle): read-only files (interface,
  fonts, frames, FFmpeg) are inside the application folder, and the user's data (projects,
  downloaded AI models) goes to %LOCALAPPDATA%\\ClipsTwitch.
"""

import os
import sys
from pathlib import Path

APPLICATION_NAME = "ClipsTwitch"
BACKEND_ROOT = Path(__file__).resolve().parent.parent
REPOSITORY_ROOT = BACKEND_ROOT.parent


def is_packaged_application() -> bool:
    return bool(getattr(sys, "frozen", False))


def bundle_dir() -> Path:
    """Folder holding the read-only files shipped with the application."""
    return Path(getattr(sys, "_MEIPASS", BACKEND_ROOT))


def user_data_dir() -> Path:
    """Folder for the user's data when running as the installed application."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / APPLICATION_NAME
    return Path.home() / ".local" / "share" / APPLICATION_NAME.lower()


def default_workspace_dir() -> Path:
    return user_data_dir() / "workspace" if is_packaged_application() else REPOSITORY_ROOT / "workspace"


def default_models_dir() -> Path:
    return user_data_dir() / "models" if is_packaged_application() else BACKEND_ROOT / "models"


def default_frontend_dist_dir() -> Path:
    """The built interface (``npm run build``), served by the backend in application mode."""
    return bundle_dir() / "frontend" if is_packaged_application() else REPOSITORY_ROOT / "frontend" / "dist"


def bundled_tool(executable_name: str) -> str:
    """A tool shipped in the application's ``ffmpeg`` folder, else the one on the PATH."""
    suffix = ".exe" if sys.platform == "win32" else ""
    bundled = bundle_dir() / "ffmpeg" / f"{executable_name}{suffix}"
    return str(bundled) if bundled.is_file() else executable_name
