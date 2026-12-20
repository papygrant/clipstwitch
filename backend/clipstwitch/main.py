"""FastAPI entry point: ``uvicorn clipstwitch.main:create_app --factory``."""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api import frames, jobs, layouts, media, preferences, projects, templates
from .api.errors import register_error_handlers
from .api.frontend import mount_frontend
from .container import Container, build_container
from .settings import Settings, get_settings


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = settings or get_settings()
    container = container or build_container(settings)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        container.jobs.shutdown()

    app = FastAPI(title="ClipsTwitch", lifespan=lifespan)
    app.state.container = container
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.frontend_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    register_error_handlers(app)
    for router in (
        projects.router,
        jobs.router,
        layouts.router,
        frames.router,
        preferences.router,
        templates.router,
        media.router,
    ):
        app.include_router(router)
    app.mount("/assets/fonts", StaticFiles(directory=settings.fonts_dir), name="fonts")
    mount_frontend(app, settings.frontend_dist_dir)  # last: it answers every other path
    return app
