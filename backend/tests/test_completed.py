"""Tests for the finished-assignment record endpoints.

These records are what the planner learns from: predicted time against actual time.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def record(task_id: str = "t1", **changes: Any) -> dict[str, Any]:
    return {
        "taskId": task_id, "title": "Problem set 3", "course": "CIS 1600",
        "type": "assignment", "predictedMin": 240, "actualMin": 300,
        "at": 1790000000000, "sample": False, **changes,
    }  # fmt: skip


def test_no_records_at_first() -> None:
    response = client.get("/completed")
    assert response.status_code == 200
    assert response.json() == []


def test_saving_a_record_returns_it_unchanged() -> None:
    response = client.put("/completed/t1", json=record())
    assert response.status_code == 200
    assert response.json() == record()


def test_records_are_listed_in_the_order_saved() -> None:
    for task_id in ("t1", "t2", "t3"):
        client.put(f"/completed/{task_id}", json=record(task_id))
    assert [r["taskId"] for r in client.get("/completed").json()] == ["t1", "t2", "t3"]


def test_saving_again_replaces_the_record_and_keeps_one() -> None:
    """A retry, or a correction, must not create a second training example."""
    client.put("/completed/t1", json=record())
    corrected = record(actualMin=330)
    assert client.put("/completed/t1", json=corrected).status_code == 200
    assert client.get("/completed").json() == [corrected]


def test_the_students_own_guess_and_confirmed_total_are_kept() -> None:
    """The two fields the duration-estimation work adds (branch feat/duration-estimation)."""
    with_guess = record(originalEstimateMin=180, confirmedActualMin=310)
    assert client.put("/completed/t1", json=with_guess).json() == with_guess
    assert client.get("/completed").json() == [with_guess]


def test_a_record_keeps_whether_it_is_sample_data() -> None:
    """Demo records stay labeled, so they can be left out of accuracy numbers."""
    client.put("/completed/t1", json=record("t1", sample=True))
    client.put("/completed/t2", json=record("t2", sample=False))
    assert [r["sample"] for r in client.get("/completed").json()] == [True, False]


def without(field: str) -> dict[str, Any]:
    return {k: v for k, v in record().items() if k != field}


@pytest.mark.parametrize(
    "bad",
    [
        record(actualMin=-10),  # durations are never negative
        record(predictedMin=12.5),  # durations are whole minutes
        record(confirmedActualMin=-1),
        record(type="chore"),  # not a known task type
        without("sample"),  # every record must say whether it is sample data
        record(notAField=1),  # misspelled fields are caught
    ],
    ids=["negative", "fractional", "negative-confirmed", "unknown-type", "unlabeled", "unknown"],
)
def test_a_bad_record_is_refused_and_not_saved(bad: dict[str, Any]) -> None:
    assert client.put("/completed/t1", json=bad).status_code == 422
    assert client.get("/completed").json() == []


def test_a_record_for_a_different_task_is_refused() -> None:
    response = client.put("/completed/t1", json=record("t2"))
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "taskId"]
    assert client.get("/completed").json() == []


def test_deleting_removes_only_that_record() -> None:
    for task_id in ("t1", "t2"):
        client.put(f"/completed/{task_id}", json=record(task_id))
    assert client.delete("/completed/t1").status_code == 204
    assert client.get("/completed").json() == [record("t2")]


def test_deleting_a_missing_record_is_not_found() -> None:
    assert client.delete("/completed/no-such-task").status_code == 404
