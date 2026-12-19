"""Stores each project's data in its own folder of the workspace.

    workspace/projects/<project id>/
        project.json
        work/            (temporary files: subtitles, banner, ...)

The videos themselves live in the folders chosen by the user (see StoragePreferences).
"""

import shutil
import threading
from pathlib import Path

from ..domain.project import Project


class ProjectNotFoundError(LookupError):
    def __init__(self, project_id: str):
        super().__init__(f"Projet introuvable : {project_id}")
        self.project_id = project_id


class ProjectRepository:
    PROJECT_FILENAME = "project.json"

    def __init__(self, projects_dir: Path):
        self._projects_dir = projects_dir
        self._projects_dir.mkdir(parents=True, exist_ok=True)
        self._write_lock = threading.Lock()

    # --- paths -----------------------------------------------------------------

    def project_dir(self, project_id: str) -> Path:
        if not project_id.isalnum():
            raise ProjectNotFoundError(project_id)
        return self._projects_dir / project_id

    def work_dir(self, project_id: str) -> Path:
        return self._ensure_dir(self.project_dir(project_id) / "work")

    # --- persistence -------------------------------------------------------------

    def save(self, project: Project) -> Project:
        project_file = self._ensure_dir(self.project_dir(project.id)) / self.PROJECT_FILENAME
        temporary_file = project_file.with_suffix(".json.tmp")
        with self._write_lock:
            temporary_file.write_text(project.model_dump_json(indent=2), encoding="utf-8")
            temporary_file.replace(project_file)
        return project

    def get(self, project_id: str) -> Project:
        project_file = self.project_dir(project_id) / self.PROJECT_FILENAME
        if not project_file.is_file():
            raise ProjectNotFoundError(project_id)
        return Project.model_validate_json(project_file.read_text(encoding="utf-8"))

    def list_all(self) -> list[Project]:
        projects = []
        for project_file in self._projects_dir.glob(f"*/{self.PROJECT_FILENAME}"):
            projects.append(Project.model_validate_json(project_file.read_text(encoding="utf-8")))
        return sorted(projects, key=lambda project: project.created_at, reverse=True)

    def delete(self, project_id: str) -> None:
        """Forget the project. The user's video files are kept."""
        project_dir = self.project_dir(project_id)
        if not project_dir.is_dir():
            raise ProjectNotFoundError(project_id)
        shutil.rmtree(project_dir)

    @staticmethod
    def _ensure_dir(path: Path) -> Path:
        path.mkdir(parents=True, exist_ok=True)
        return path
