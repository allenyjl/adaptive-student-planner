"""The database connection and its tables.

PROPOSED: SQLite for now, a single file on this computer, so nothing has to be hosted or
signed up for. The team has not chosen a database (question 4 in plan/questions.md).
The code uses SQLAlchemy, so moving to Postgres (or Supabase, which is Postgres) means
setting DATABASE_URL, not rewriting this file.

Where the data goes is set by the DATABASE_URL environment variable, for example
  sqlite:///./planner.db                         (the default: a file in backend/)
  postgresql+psycopg://user:password@host/dbname (would also need the psycopg package)

How items are stored: each table keeps one item per row as JSON, exactly as the API
received it, plus a counter that records the order items were first saved. The models in
app/models.py stay the single description of what a task or block contains, so adding a
field to a model needs no database change. The cost is that the database cannot search
inside an item; any field that needs searching gets its own column (blocks.task_id does).

NOT YET: no migrations. Tables are created when the server starts if they are missing.
A change to a table's columns needs a migration tool (for example Alembic) before any
real student data is stored.
"""

import os
from collections.abc import Iterator
from functools import cache
from uuid import uuid4

from sqlalchemy import (
    Column,
    Connection,
    Engine,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    event,
    insert,
    select,
)

DEFAULT_DATABASE_URL = "sqlite:///./planner.db"

metadata = MetaData()


def item_table(name: str, *extra: Column[str]) -> Table:
    """A table holding one kind of item as JSON, in the order the items were first saved.

    seq: a counter the database fills in; sorting by it gives oldest first.
    id: the item's own id, chosen by the web app.
    """
    return Table(
        name,
        metadata,
        Column("seq", Integer, primary_key=True, autoincrement=True),
        Column("id", String, nullable=False, unique=True),
        *extra,
        Column("data", Text, nullable=False),
    )


tasks_table = item_table("tasks")
# task_id is copied out of the JSON so the blocks of a deleted task can be found and deleted.
blocks_table = item_table("blocks", Column("task_id", String, nullable=True, index=True))
completed_table = item_table("completed")  # id is the finished task's id

# At most one row: the student's preferences.
prefs_table = Table(
    "prefs",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("data", Text, nullable=False),
)

# Facts about the database itself, as key and value. Holds "store_id".
meta_table = Table(
    "meta",
    metadata,
    Column("key", String, primary_key=True),
    Column("value", String, nullable=False),
)


def database_url() -> str:
    """Where the data is kept: DATABASE_URL if it is set, otherwise a SQLite file."""
    return os.environ.get("DATABASE_URL") or DEFAULT_DATABASE_URL


@cache
def _database() -> tuple[Engine, str]:
    """Set up the database once: connect, create missing tables, read the store id."""
    engine = create_engine(database_url())
    if engine.dialect.name == "sqlite":
        _use_real_sqlite_transactions(engine)
    metadata.create_all(engine)
    return engine, _ensure_store_id(engine)


def get_engine() -> Engine:
    """The connection pool for the whole server, with the tables in place."""
    return _database()[0]


def _use_real_sqlite_transactions(engine: Engine) -> None:
    """Make SQLite lock the database at the start of each transaction.

    Python's sqlite3 module starts transactions late by default, which lets two requests
    read the same data before either writes. BEGIN IMMEDIATE makes the second one wait.
    This is SQLAlchemy's documented recipe for SQLite.
    """

    @event.listens_for(engine, "connect")
    def _no_automatic_begin(dbapi_connection, _record):  # type: ignore[no-untyped-def]
        dbapi_connection.isolation_level = None

    @event.listens_for(engine, "begin")
    def _begin_immediate(connection):  # type: ignore[no-untyped-def]
        connection.exec_driver_sql("BEGIN IMMEDIATE")


def get_connection() -> Iterator[Connection]:
    """A connection for one request, inside one transaction.

    If the request finishes, everything it changed is saved together. If anything goes
    wrong (an error, or a refused request), nothing it changed is saved. FastAPI calls
    this once per request and shares the connection with every store that request uses.
    """
    with get_engine().begin() as connection:
        yield connection


def _ensure_store_id(engine: Engine) -> str:
    """The database's store id. A new database is given one; an existing one keeps its own."""
    with engine.begin() as connection:
        found: str | None = connection.execute(
            select(meta_table.c.value).where(meta_table.c.key == "store_id")
        ).scalar_one_or_none()
        if found is not None:
            return found
        new_id = uuid4().hex
        connection.execute(insert(meta_table).values(key="store_id", value=new_id))
        return new_id


def get_store_id() -> str:
    """Identifies this copy of the data, for as long as the database exists.

    The web app remembers it: if it changes, the database was replaced or emptied, and the
    web app sends everything again. FastAPI calls this for each request.
    """
    return _database()[1]


def reset_database() -> None:
    """Delete every task, block, record, and preference. Used by tests only.

    The store id is kept, so tests can compare against it.
    """
    with get_engine().begin() as connection:
        for table in (tasks_table, blocks_table, completed_table, prefs_table):
            connection.execute(delete(table))
