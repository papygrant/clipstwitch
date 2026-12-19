"""HTTP routes to follow background jobs."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException

from ..container import Container
from ..jobs.job_manager import Job
from .dependencies import get_container

router = APIRouter(prefix="/api/jobs", tags=["jobs"])


@router.get("/{job_id}")
def get_job(job_id: str, container: Annotated[Container, Depends(get_container)]) -> Job:
    job = container.jobs.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable")
    return job
