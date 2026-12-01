# Backend

Status: **Proposed**, on branch `feat/backend-fastapi`. The team has not chosen the backend
yet ([question 4](../plan/questions.md)); this is a skeleton to review, not a decision.

A FastAPI server that keeps its data in a SQLite database. There are no accounts yet. The web app can save to it when
switched on; see [web/README.md](../web/README.md#save-to-the-backend-optional-proposed).

| Endpoint | What it does |
| --- | --- |
| `GET /health` | Confirms the server runs |
| `POST /tasks` | Saves a new task (the `Task` shape in `app/models.py`) |
| `GET /tasks` | Lists every saved task, oldest first |
| `PATCH /tasks/{id}` | Changes some fields of a task; send only the fields that change |
| `DELETE /tasks/{id}` | Deletes a task and every calendar block that belongs to it |
| `POST /blocks` | Saves a new calendar block (the `Block` shape); its task, if it has one, must exist |
| `GET /blocks` | Lists every saved calendar block, oldest first |
| `PATCH /blocks/{id}` | Changes some fields of a block, for example its times or its state |
| `DELETE /blocks/{id}` | Deletes one calendar block |
| `GET /prefs` | The student's saved preferences; 404 until some are saved |
| `PUT /prefs` | Saves the preferences, replacing any saved before (the `Prefs` shape) |
| `GET /completed` | Lists finished-assignment records (predicted against actual time), oldest first |
| `PUT /completed/{taskId}` | Saves the record for one finished assignment; saving again replaces it |
| `DELETE /completed/{taskId}` | Deletes one record. Deleting a task does not delete its record |
| `GET /sync` | Everything the server holds, in one answer, with a `storeId` that changes when the data is lost |
| `POST /sync` | Applies many changes together (tasks, blocks, finished-assignment records, preferences): all of them, or none. Safe to retry |

Tasks, blocks, finished-assignment records, and preferences are kept in a database, so they survive a
restart. Every caller still sees the same ones (no accounts). Each request is one database
transaction: its changes are saved together or not at all. The web app's scheduling engine still
decides where sessions go; the server stores what it decided.

## The database (proposed)

SQLite, through SQLAlchemy, is a proposal: the team has not chosen a database
([question 4](../plan/questions.md)). SQLite needs nothing hosted; the data is one file.

- **Where the data goes:** the `DATABASE_URL` environment variable. Unset, it is
  `sqlite:///./planner.db`, a file in `backend/` that git ignores. Delete the file to start over.
  Moving to Postgres (or Supabase) means setting `DATABASE_URL` and adding a Postgres driver.
- **How it is stored:** one table per kind (`tasks`, `blocks`, `completed`), one row per item, with
  the item as JSON exactly as the web app sent it. `prefs` holds one row, and `meta` holds the
  store id. The models in `app/models.py` stay the one description of each item, so adding a field
  needs no database change. Blocks also keep `task_id` in its own column, to delete a task's blocks.
- **Store id:** made once per database and kept, so `GET /sync` reports the same `storeId` across
  restarts. It changes only when the database file is replaced.
- **Tests** use a throwaway database file and never touch `planner.db`.
- **Not yet:** migrations. Tables are created at startup if missing; changing a table's columns
  will need a migration tool (for example Alembic) before real student data is stored. No
  accounts or per-student ownership either.

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Python 3.12 or newer.

```bash
cd backend
uv sync
```

## Run it

```bash
uv run fastapi dev app/main.py
```

Then open <http://127.0.0.1:8000/health> (should show `{"status":"ok"}`) or
<http://127.0.0.1:8000/docs> for the interactive API page.

## Check it

From the repository root, `./scripts/check.sh` runs lint (ruff), type checks (mypy), and
tests (pytest) for the backend along with the web app. For the backend alone:

```bash
uv run ruff check . && uv run mypy app && uv run pytest
```

## Layout

```
app/main.py           the server and its endpoints
app/models.py         the data shapes, mirroring web/src/domain/types.ts
app/store.py          reading and saving each kind of item, for the endpoints
app/db.py             the database connection and its tables
tests/                tests for the endpoints and the models
tests/fixtures/       the web app's own sample data, used as test input
pyproject.toml        dependencies and tool settings
uv.lock               exact dependency versions (commit this; do not edit by hand)
```
