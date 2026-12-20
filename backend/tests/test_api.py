"""End to end through the HTTP API: upload, analyse, transcribe, edit, export."""

import time

import pytest
from fastapi.testclient import TestClient

from clipstwitch.analysis.scene_analyzer import SceneAnalyzer
from clipstwitch.container import ExternalTools, build_container
from clipstwitch.domain.preferences import StoragePreferences
from clipstwitch.main import create_app
from clipstwitch.settings import Settings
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
    tools = ExternalTools(
        scene_analyzer_factory=lambda: SceneAnalyzer(BrightSquareFaceDetector()),
        transcriber=ScriptedTranscriber(
            [TranscribedWord(0.5, 1.0, "Salut"), TranscribedWord(1.0, 1.5, "le chat !")]
        ),
        clip_downloader=CopyingClipDownloader(moving_square_video),
        default_folders=StoragePreferences(
            sources_dir=tmp_path / "horizontal", exports_dir=tmp_path / "vertical"
        ),
    )
    container = build_container(settings, tools)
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


def _frame_brightness(video, at_seconds: float) -> float:
    """Average brightness (0..255) of the frame at ``at_seconds``."""
    import subprocess

    raw = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-ss",
            f"{at_seconds}",
            "-i",
            str(video),
            "-frames:v",
            "1",
            "-vf",
            "scale=54:96,format=gray",
            "-f",
            "rawvideo",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return sum(raw) / len(raw)


def test_effects_stickers_and_sounds_end_up_in_the_export(client, moving_square_video, tmp_path):
    import io
    import subprocess

    from PIL import Image

    sticker_png = io.BytesIO()
    Image.new("RGBA", (200, 100), (255, 0, 0, 255)).save(sticker_png, format="PNG")
    sticker = client.post(
        "/api/media", files={"file": ("rouge.png", sticker_png.getvalue(), "image/png")}
    ).json()
    sound_path = tmp_path / "boom.wav"
    subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=80:d=0.5", str(sound_path)], check=True
    )
    sound = client.post(
        "/api/media", files={"file": ("boom.wav", sound_path.read_bytes(), "audio/wav")}
    ).json()
    assert (sticker["kind"], sound["kind"]) == ("image", "sound")
    assert sound["duration_seconds"] == pytest.approx(0.5, abs=0.05)
    assert [media["id"] for media in client.get("/api/media?kind=image").json()] == [sticker["id"]]
    refused = client.post("/api/media", files={"file": ("notes.txt", b"pas une image", "text/plain")})
    assert refused.status_code == 422

    with moving_square_video.open("rb") as video:
        project = client.post("/api/projects", files={"video": ("clip.mp4", video, "video/mp4")}).json()
    effects = [
        {"kind": "zap", "start_seconds": 0, "duration_seconds": 0.6},
        {"kind": "zoom", "start_seconds": 0.6, "duration_seconds": 0.8, "motion": "progressive"},
        {"kind": "shake", "start_seconds": 1.4, "duration_seconds": 0.4},
        {"kind": "color_filter", "start_seconds": 1.8, "duration_seconds": 0.4, "color_filter": "vintage"},
        {"kind": "flash", "start_seconds": 2.2, "duration_seconds": 0.3, "intensity": 1},
        {"kind": "fade", "start_seconds": 2.6, "duration_seconds": 0.4},
        {"kind": "text", "start_seconds": 0.5, "duration_seconds": 1.5, "text": "WOW", "animation": "slide"},
        {"kind": "sticker", "start_seconds": 1, "duration_seconds": 1, "media_id": sticker["id"]},
        {"kind": "sound", "start_seconds": 1, "duration_seconds": 0.5, "media_id": sound["id"]},
        {"kind": "speed", "start_seconds": 3, "duration_seconds": 1, "factor": 0.5},
    ]
    project = client.patch(f"/api/projects/{project['id']}", json={"effects": effects}).json()
    assert [effect["kind"] for effect in project["effects"]][:2] == ["zap", "text"]
    text_effect = next(effect for effect in project["effects"] if effect["kind"] == "text")
    text_image = client.get(f"/api/projects/{project['id']}/effects/{text_effect['id']}/image.png")
    assert text_image.headers["content-type"] == "image/png"

    render_job = wait_for_job(
        client, client.post(f"/api/projects/{project['id']}/renders").json(), timeout_seconds=180
    )
    assert render_job["status"] == "succeeded", render_job.get("error")
    exported = render_job["result"]["path"]
    duration = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", exported],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    assert float(duration) == pytest.approx(5, abs=0.15)  # 4 s, with the last second slowed down by 2
    assert _frame_brightness(exported, 2.22) > _frame_brightness(exported, 2.9) + 60  # flash vs dip to black
