"""Tests for the database: saved data survives a restart; a failed request saves nothing."""

import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app import db
from app.main import app
from app.store import CompletedStore

SAMPLE: dict[str, Any] = json.loads(
    (Path(__file__).parent / "fixtures" / "sample_state.json").read_text()
)
TASKS: list[dict[str, Any]] = SAMPLE["tasks"]
BLOCKS: list[dict[str, Any]] = SAMPLE["blocks"]
PREFS: dict[str, Any] = SAMPLE["prefs"]

client = TestClient(app)


def restart_server() -> None:
    """Forget the connection and the store id, as a restarted server would.

    The next request connects again and reads everything from the database file.
    """
    db.get_engine().dispose()
    db._database.cache_clear()


def test_saved_data_survives_a_restart() -> None:
    response = client.post(
        "/sync", json={"tasks": {"save": TASKS}, "blocks": {"save": BLOCKS}, "prefs": PREFS}
    )
    assert response.status_code == 200
    store_id = response.json()["storeId"]

    restart_server()

    snapshot = client.get("/sync").json()
    assert snapshot["tasks"] == TASKS
    assert snapshot["blocks"] == BLOCKS
    assert snapshot["prefs"] == PREFS
    assert snapshot["storeId"] == store_id  # same data, so the web app need not resend


def test_the_store_id_differs_between_database_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    main_id = client.get("/sync").json()["storeId"]
    restart_server()
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path}/other.db")
    try:
        assert client.get("/sync").json()["storeId"] != main_id
    finally:
        restart_server()
        monkeypatch.undo()
    assert client.get("/sync").json()["storeId"] == main_id


def test_a_changed_item_keeps_its_place_in_the_list() -> None:
    for task in TASKS:
        assert client.post("/tasks", json=task).status_code == 201
    first = TASKS[0]
    assert client.patch(f"/tasks/{first['id']}", json={"title": "Renamed"}).status_code == 200
    ids = [task["id"] for task in client.get("/tasks").json()]
    assert ids == [task["id"] for task in TASKS]


def test_a_sync_that_fails_partway_saves_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    """If the server breaks after saving some changes, those changes are undone too."""

    def broken_save(self: CompletedStore, record: Any) -> Any:
        raise RuntimeError("the disk is full")

    monkeypatch.setattr(CompletedStore, "save", broken_save)
    record = {
        "taskId": TASKS[0]["id"], "title": "Problem set 3", "course": "CIS 1600",
        "type": "assignment", "predictedMin": 240, "actualMin": 300,
        "at": 1790000000000, "sample": False,
    }  # fmt: skip
    failing_client = TestClient(app, raise_server_exceptions=False)
    response = failing_client.post(
        "/sync",
        json={
            "tasks": {"save": TASKS},
            "blocks": {"save": BLOCKS},
            "completed": {"save": [record]},
        },
    )
    assert response.status_code == 500
    assert client.get("/tasks").json() == []  # saved before the failure, then undone
    assert client.get("/blocks").json() == []
