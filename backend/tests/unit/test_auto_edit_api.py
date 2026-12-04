"""Auto Edit routes without PostgreSQL: the beta switch, the library listing and uploads."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient

from src.auto_edit import env
from src.api.routes import auto_edit as auto_edit_api


def _app() -> FastAPI:
    async def database():
        yield SimpleNamespace()

    app = FastAPI()
    app.include_router(auto_edit_api.router)
    app.dependency_overrides[auto_edit_api.get_db] = database
    return app


async def _request(method: str, path: str, **kwargs):
    async with AsyncClient(transport=ASGITransport(app=_app()), base_url="http://test") as client:
        return await client.request(method, path, **kwargs)


@pytest.fixture(autouse=True)
def user(monkeypatch):
    monkeypatch.setattr(auto_edit_api, "resolve_authenticated_user_id", AsyncMock(return_value="user-1"))


@pytest.fixture
def music_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("AUTO_EDIT_MUSIC_DIR", str(tmp_path))
    return tmp_path


async def test_disabled_reports_not_enabled_without_tracks(monkeypatch, music_dir):
    monkeypatch.setattr(env, "auto_edit_beta", lambda: False)
    (music_dir / "lofi.mp3").write_bytes(b"x")

    response = await _request("GET", "/auto-edit")
    assert response.status_code == 200
    assert response.json() == {"enabled": False, "tracks": []}


async def test_enabled_lists_tracks_without_paths(monkeypatch, music_dir):
    monkeypatch.setattr(env, "auto_edit_beta", lambda: True)
    (music_dir / "Night Drive.mp3").write_bytes(b"x")

    response = await _request("GET", "/auto-edit")
    assert response.status_code == 200
    assert response.json() == {"enabled": True, "tracks": [{"id": "night-drive", "label": "Night Drive"}]}


async def test_disabled_refuses_track_routes(monkeypatch, music_dir):
    monkeypatch.setattr(env, "auto_edit_beta", lambda: False)
    assert (await _request("GET", "/auto-edit/tracks")).status_code == 404
    upload = await _request("POST", "/auto-edit/tracks", files={"file": ("song.mp3", b"abc", "audio/mpeg")})
    assert upload.status_code == 404


async def test_upload_stores_a_playable_track(monkeypatch, music_dir):
    monkeypatch.setattr(env, "auto_edit_beta", lambda: True)

    response = await _request("POST", "/auto-edit/tracks", files={"file": ("My Song.mp3", b"abc", "audio/mpeg")})

    assert response.status_code == 200, response.text
    track = response.json()["track"]
    assert set(track) == {"id", "label"}
    assert (music_dir / "uploads" / f"{track['id']}.mp3").read_bytes() == b"abc"


async def test_upload_rejects_other_types(monkeypatch, music_dir):
    monkeypatch.setattr(env, "auto_edit_beta", lambda: True)

    response = await _request("POST", "/auto-edit/tracks", files={"file": ("clip.mp4", b"abc", "video/mp4")})

    assert response.status_code == 422
