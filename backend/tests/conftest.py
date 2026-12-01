"""Setup shared by every test file."""

import os
import tempfile
from collections.abc import Iterator

# Tests use their own database file, made fresh for each test run, never a real one: tests
# delete everything. This runs before any test imports the app, so the app sees it first.
_test_dir = tempfile.mkdtemp(prefix="planner-tests-")
os.environ["DATABASE_URL"] = f"sqlite:///{_test_dir}/test.db"

import pytest  # noqa: E402

from app.db import reset_database  # noqa: E402


@pytest.fixture(autouse=True)
def empty_database() -> Iterator[None]:
    """Every test starts and ends with nothing saved."""
    reset_database()
    yield
    reset_database()
