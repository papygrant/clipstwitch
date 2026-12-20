"""End to end through the HTTP API: upload, analyse, transcribe, edit, export."""

import time

import pytest
from fastapi.testclient import TestClient

from clipstwitch.analysis.scene_analyzer import SceneAnalyzer
from clipstwitch.container import Container
from clipstwitch.domain.preferences import StoragePreferences
from clipstwitch.jobs.job_manager import JobManager
from clipstwitch.main import create_app
from clipstwitch.rendering.intro_text_renderer import IntroTextRenderer
from clipstwitch.rendering.overlay_composer import OverlayComposer
from clipstwitch.rendering.render_pipeline import VerticalVideoRenderer
from clipstwitch.services.preferences_service import PreferencesService
from clipstwitch.services.project_service import ProjectService
from clipstwitch.services.template_service import TemplateService
from clipstwitch.settings import Settings
from clipstwitch.storage.frame_library import FrameLibrary
from clipstwitch.storage.preferences_repository import PreferencesRepository
from clipstwitch.storage.project_repository import ProjectRepository
from clipstwitch.storage.template_repository import TemplateRepository
from clipstwitch.transcription.transcriber import TranscribedWord

from .fakes import BrightSquareFaceDetector, CopyingClipDownloader, ScriptedTranscriber


@pytest.fixture
def client(tmp_path, moving_square_video):
    dist_dir = tmp_path / "dist"
    (dist_dir / "assets").mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html>ClipsTwitch</html>")
    (dist_dir / "assets" / "app.js").write_text("console.log('ok')")
    settings = Settings(
        workspace_dir=tmp_path / "workspace", video_encoder="libx264", frontend_dist_dir=dist_dir
    )
    default_folders = StoragePreferences(
        sources_dir=tmp_path / "horizontal", exports_dir=tmp_path / "vertical"
    )
    preferences = PreferencesService(PreferencesRepository(settings.preferences_file, default_folders))
    jobs = JobManager()
    frames = FrameLibrary(settings.builtin_frames_dir, settings.user_frames_dir)
    overlay_composer = OverlayComposer(settings.fonts_dir, frames)
    renderer = VerticalVideoRenderer(
        settings.fonts_dir, overlay_composer, settings.ffmpeg_binary, settings.video_encoder
    )
    project_repository = ProjectRepository(settings.projects_dir)
    projects = ProjectService(
        repository=project_repository,
        preferences=preferences,
        jobs=jobs,
        scene_analyzer_factory=lambda: SceneAnalyzer(BrightSquareFaceDetector()),
        transcriber=ScriptedTranscriber(
            [TranscribedWord(0.5, 1.0, "Salut"), TranscribedWord(1.0, 1.5, "le chat !")]
        ),
        renderer=renderer,
        clip_downloader=CopyingClipDownloader(moving_square_video),
        ffprobe_binary=settings.ffprobe_binary,
    )
    container = Container(
        settings=settings,
        jobs=jobs,
        preferences=preferences,
        projects=projects,
        templates=TemplateService(TemplateRepository(settings.templates_file), project_repository),
        frames=frames,
        overlay_composer=overlay_composer,
        intro_text_renderer=IntroTextRenderer(settings.fonts_dir),
    )
    with TestClient(create_app(settings, container)) as test_client:
        yield test_client


def wait_for_job(client: TestClient, job: dict, timeout_seconds: float = 60) -> dict:
    deadline = time.monotonic() + timeout_seconds
    while job["status"] in ("queued", "running"):
        assert time.monotonic() < deadline, "la tâche ne se termine pas"
        time.sleep(0.2)
        job = client.get(f"/api/jobs/{job['id']}").json()
    assert job["status"] == "succeeded", job["error"]
    return job


def test_full_editing_flow(client, moving_square_video):
    with moving_square_video.open("rb") as video:
        response = client.post("/api/projects", files={"video": ("mon clip.mp4", video, "video/mp4")})
    assert response.status_code == 201
    project = response.json()
    assert project["name"] == "mon clip" and len(project["scenes"]) == 1

    wait_for_job(client, client.post(f"/api/projects/{project['id']}/analysis").json())
    wait_for_job(client, client.post(f"/api/projects/{project['id']}/transcription").json())
    project = client.get(f"/api/projects/{project['id']}").json()
    assert len(project["scenes"]) == 2
    assert [cue["text"] for cue in project["subtitles"]] == ["Salut le chat !"]

    intro = {**project["intro_text"], "enabled": True, "text": "Le boss final !", "duration_seconds": 1.5}
    edited = client.patch(
        f"/api/projects/{project['id']}",
        json={"branding": {**project["branding"], "channel_name": "papy_grant"}, "intro_text": intro},
    ).json()
    assert edited["branding"]["channel_name"] == "papy_grant"
    assert edited["intro_text"]["text"] == "Le boss final !"
    for image in ("overlay.png", "intro.png"):
        assert client.get(f"/api/projects/{project['id']}/{image}").headers["content-type"] == "image/png"

    render_job = wait_for_job(client, client.post(f"/api/projects/{project['id']}/renders").json())
    download = client.get(f"/api/projects/{project['id']}/exports/{render_job['result']['export_id']}")
    assert download.status_code == 200 and len(download.content) > 10_000
    assert render_job["result"]["path"].endswith("mon clip - vertical.mp4")


def test_videos_are_saved_in_the_folders_chosen_by_the_user(client, moving_square_video, tmp_path):
    chosen = {"sources_dir": str(tmp_path / "mes clips"), "exports_dir": str(tmp_path / "mes shorts")}
    assert client.put("/api/preferences", json=chosen).status_code == 200

    with moving_square_video.open("rb") as video:
        project = client.post("/api/projects", files={"video": ("clip.mp4", video, "video/mp4")}).json()
    render_job = wait_for_job(client, client.post(f"/api/projects/{project['id']}/renders").json())

    assert (tmp_path / "mes clips" / "clip.mp4").is_file()
    assert (tmp_path / "mes shorts" / "clip - vertical.mp4").is_file()
    assert render_job["result"]["path"] == str(tmp_path / "mes shorts" / "clip - vertical.mp4")


def test_relative_folders_are_refused(client):
    response = client.put("/api/preferences", json={"sources_dir": "clips", "exports_dir": "shorts"})

    assert response.status_code == 422


def test_import_from_a_clip_link_creates_a_project(client):
    job = client.post(
        "/api/projects/import-url", json={"url": "https://www.twitch.tv/papy_grant/clip/Exemple"}
    ).json()

    project_id = wait_for_job(client, job)["result"]["project_id"]

    assert client.get(f"/api/projects/{project_id}").json()["name"] == "Clip téléchargé"


def test_unknown_project_returns_404(client):
    assert client.get("/api/projects/inconnu").status_code == 404


def test_the_built_interface_is_served_with_the_api(client):
    assert "ClipsTwitch" in client.get("/").text
    assert "ClipsTwitch" in client.get("/projects/abc").text  # handled by the Vue router
    assert client.get("/assets/app.js").text == "console.log('ok')"
    assert client.get("/assets/fonts/Inter-Black.ttf").status_code == 200
    assert client.get("/api/inconnu").status_code == 404


def test_a_saved_template_is_reused_on_another_clip(client, moving_square_video):
    def upload() -> dict:
        with moving_square_video.open("rb") as video:
            return client.post("/api/projects", files={"video": ("clip.mp4", video, "video/mp4")}).json()

    first_clip, second_clip = upload(), upload()
    wait_for_job(client, client.post(f"/api/projects/{first_clip['id']}/analysis").json())
    first_clip = client.patch(
        f"/api/projects/{first_clip['id']}",
        json={
            "branding": {"channel_name": "autre_chaine"},
            "intro_text": {"enabled": True, "text": "Clutch !"},
        },
    ).json()

    template = client.post(
        "/api/templates",
        json={
            "name": "Scène Minecraft",
            "project_id": first_clip["id"],
            "parts": {"subtitle_style": False},
        },
    ).json()
    assert template["subtitle_style"] is None
    assert [listed["name"] for listed in client.get("/api/templates").json()] == ["Scène Minecraft"]

    applied = client.post(
        f"/api/templates/{template['id']}/applications", json={"project_id": second_clip["id"]}
    ).json()
    assert applied["branding"]["channel_name"] == "autre_chaine"
    assert applied["intro_text"]["text"] == "Clutch !"
    assert applied["scenes"][0]["layout"] == first_clip["scenes"][0]["layout"]
    assert applied["scenes"][0]["cam_crop"] == pytest.approx(first_clip["scenes"][0]["cam_crop"])
    assert (
        client.get(f"/api/projects/{second_clip['id']}").json()["branding"]["channel_name"] == "autre_chaine"
    )

    renamed = client.patch(f"/api/templates/{template['id']}", json={"name": "Minecraft"}).json()
    assert renamed["name"] == "Minecraft"
    assert client.delete(f"/api/templates/{template['id']}").status_code == 204
    assert client.get("/api/templates").json() == []
    assert client.delete(f"/api/templates/{template['id']}").status_code == 404
