"""Identifiers and timestamps shared by every model of the domain."""

from datetime import datetime, timezone
from uuid import uuid4


def new_id() -> str:
    return uuid4().hex[:12]


def utc_now() -> datetime:
    return datetime.now(timezone.utc)
