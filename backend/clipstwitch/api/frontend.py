"""Serves the built interface, so the installed application needs a single program."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse


def mount_frontend(app: FastAPI, dist_dir: Path) -> None:
    """Serve ``dist_dir``; unknown paths get index.html (the Vue router handles them)."""
    index_file = dist_dir / "index.html"
    if not index_file.is_file():
        return  # development: Vite serves the interface
    resolved_dist = dist_dir.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def serve_frontend(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(status_code=404)
        requested = (dist_dir / path).resolve()
        if path and requested.is_file() and requested.is_relative_to(resolved_dist):
            return FileResponse(requested)
        return FileResponse(index_file)
