"""Auto Edit (beta) on PostgreSQL: the auto_edit column through create, read, dedupe and detail."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from uuid import uuid4

import pytest
from sqlalchemy import text

from src.repositories.task_repository import TaskRepository
from tests.fixtures.factories import create_user

YOUTUBE_URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


def headers_for(user_id: str, **extra: str) -> dict[str, str]:
    timestamp = str(int(time.time()))
    signature = hmac.new(
        b"test-backend-auth-secret", f"{user_id}:{timestamp}".encode(), hashlib.sha256
    ).hexdigest()
    return {"x-vidrio-user-id": user_id, "x-vidrio-ts": timestamp, "x-vidrio-signature": signature, **extra}


@pytest.fixture(autouse=True)
def youtube_duration(monkeypatch):
    async def info(_url, **_kwargs):
        return {"duration": 600, "title": "Auto Edit source"}

    monkeypatch.setattr("src.api.routes.tasks.async_get_youtube_video_info", info)


@pytest.fixture
def auto_edit_on(monkeypatch):
    monkeypatch.setenv("AUTO_EDIT_BETA", "true")


@pytest.fixture
def create_spy(monkeypatch):
    calls: list[dict] = []
    original = TaskRepository.create_task

    async def spy(*args, **kwargs):
        calls.append(dict(kwargs))
        return await original(*args, **kwargs)

    monkeypatch.setattr(TaskRepository, "create_task", staticmethod(spy))
    return calls


async def create(client, headers, url=YOUTUBE_URL, **body):
    return await client.post(
        "/tasks/",
        headers={**headers, "content-type": "application/json"},
        content=json.dumps({"source": {"url": url}, **body}),
    )


async def stored_auto_edit(db_session, task_id):
    return (
        await db_session.execute(text("SELECT auto_edit FROM tasks WHERE id = :id"), {"id": task_id})
    ).scalar()


def _video(n: int) -> str:
    return f"https://www.youtube.com/watch?v=autoEdit{n:02d}"


async def test_create_stores_auto_edit_and_reads_it_back(client, app, db_session, auto_edit_on, create_spy):
    user_id = str(uuid4())
    await create_user(db_session, user_id=user_id)
    queued = app.state.queue_adapter.enqueued_jobs
    before = len(queued)

    response = await create(client, headers_for(user_id), url=_video(1), auto_edit={"music": True, "music_track": "lofi"})

    assert response.status_code == 200, response.text
    task_id = response.json()["task_id"]
    assert await stored_auto_edit(db_session, task_id) == {"music": True, "music_track": "lofi"}
    assert create_spy[-1]["auto_edit"] == {"music": True, "music_track": "lofi"}

    task = await TaskRepository.get_task_by_id(db_session, task_id)
    assert task["auto_edit"] == {"music": True, "music_track": "lofi"}
    detail = (await client.get(f"/tasks/{task_id}", headers=headers_for(user_id))).json()
    assert detail["auto_edit"] == {"music": True, "music_track": "lofi"}

    # The worker reads the row; job arguments do not change.
    job = queued[before]
    assert job["function_name"] == "process_video_task"
    assert len(job["args"]) == 13


async def test_dedupe_needs_the_same_auto_edit_request(client, app, db_session, auto_edit_on):
    user_id = str(uuid4())
    await create_user(db_session, user_id=user_id)
    headers = headers_for(user_id)
    url = _video(2)

    plain = (await create(client, headers, url=url)).json()["task_id"]
    lofi = (await create(client, headers, url=url, auto_edit={"music": True, "music_track": "lofi"})).json()["task_id"]
    assert lofi != plain

    assert (await create(client, headers, url=url,
                         auto_edit={"music": True, "music_track": "lofi"})).json()["task_id"] == lofi
    auto = (await create(client, headers, url=url,
                         auto_edit={"music": True})).json()["task_id"]
    assert auto not in {plain, lofi}
    # The plain request is still answered by the plain task, not by an Auto Edit one.
    assert (await create(client, headers, url=url)).json()["task_id"] == plain


async def test_beta_off_ignores_the_payload_entirely(client, db_session, create_spy, monkeypatch):
    monkeypatch.setenv("AUTO_EDIT_BETA", "false")
    user_id = str(uuid4())
    await create_user(db_session, user_id=user_id)

    response = await create(client, headers_for(user_id), url=_video(3), auto_edit={"music": "yes"})

    assert response.status_code == 200, response.text
    assert await stored_auto_edit(db_session, response.json()["task_id"]) is None
    assert "auto_edit" not in create_spy[-1]


async def test_beta_on_rejects_a_bad_payload_before_any_charge(client, db_session, auto_edit_on):
    user_id = str(uuid4())
    await create_user(db_session, user_id=user_id)

    response = await create(client, headers_for(user_id), url=_video(4), auto_edit={"music": 1})

    assert response.status_code == 422, response.text
    assert response.json()["detail"]["code"] == "INVALID_AUTO_EDIT"
