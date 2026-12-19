"""Runs long tasks (analysis, transcription, export) in the background and tracks their progress."""

import logging
import threading
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field

from ..domain.project import new_id, utc_now

logger = logging.getLogger(__name__)


class JobKind(StrEnum):
    IMPORT = "import"
    ANALYSIS = "analysis"
    TRANSCRIPTION = "transcription"
    RENDER = "render"


class JobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"


class Job(BaseModel):
    id: str = Field(default_factory=new_id)
    project_id: str | None  # None while importing: the project does not exist yet
    kind: JobKind
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0  # 0..1
    message: str = "En attente"
    error: str | None = None
    result: dict[str, Any] | None = None
    created_at: datetime = Field(default_factory=utc_now)


class ProgressReporter:
    """Handed to a task so it can report progress without knowing about jobs."""

    def __init__(self, job: Job):
        self._job = job

    def __call__(self, progress: float, message: str | None = None) -> None:
        self._job.progress = min(max(progress, 0.0), 1.0)
        if message:
            self._job.message = message


# A task receives a progress reporter and returns an optional result payload.
JobTask = Callable[[ProgressReporter], dict[str, Any] | None]


class JobManager:
    def __init__(self, max_workers: int = 2):
        self._executor = ThreadPoolExecutor(max_workers=max_workers, thread_name_prefix="job")
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()

    def submit(self, project_id: str | None, kind: JobKind, task: JobTask) -> Job:
        job = Job(project_id=project_id, kind=kind)
        with self._lock:
            self._jobs[job.id] = job
        self._executor.submit(self._run, job, task)
        return job

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def list_for_project(self, project_id: str) -> list[Job]:
        with self._lock:
            jobs = [job for job in self._jobs.values() if job.project_id == project_id]
        return sorted(jobs, key=lambda job: job.created_at, reverse=True)

    def shutdown(self) -> None:
        self._executor.shutdown(wait=False, cancel_futures=True)

    @staticmethod
    def _run(job: Job, task: JobTask) -> None:
        job.status = JobStatus.RUNNING
        job.message = "En cours"
        try:
            job.result = task(ProgressReporter(job))
            job.progress = 1.0
            job.status = JobStatus.SUCCEEDED
            job.message = "Terminé"
        except Exception as error:  # noqa: BLE001 - every failure must reach the interface
            logger.exception("Job %s (%s) failed", job.id, job.kind)
            job.status = JobStatus.FAILED
            job.error = str(error) or error.__class__.__name__
            job.message = "Échec"
