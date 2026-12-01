"""Where tasks, calendar blocks, finished-assignment records, and preferences are kept.

They are kept in the database set up in app/db.py. Each request gets its own stores, all
sharing one database transaction, so a request's changes are saved together or not at
all. The endpoints only use the methods below.

NOT YET: there are no accounts, so everyone who calls the API shares the same data.
"""

from collections.abc import Iterable
from typing import Annotated

from fastapi import Depends
from pydantic import BaseModel
from sqlalchemy import Connection, Table, delete, insert, select, update

from app.db import (
    blocks_table,
    completed_table,
    get_connection,
    prefs_table,
    tasks_table,
)
from app.db import get_store_id as get_store_id
from app.models import Block, CompletedRecord, Prefs, Task


class DuplicateIdError(Exception):
    """Raised when an item is added with an id that is already in use."""


class NotFoundError(Exception):
    """Raised when no item has the given id."""


def to_json(item: BaseModel) -> str:
    """An item as the JSON the web app sent: its own field names, only the fields it set.

    Loading this back gives an item with exactly the same fields set, so endpoints can
    still answer with only what was sent.
    """
    return item.model_dump_json(by_alias=True, exclude_unset=True)


class Store[T: BaseModel]:
    """Holds items of one kind (tasks, blocks, or records), in the order they were added."""

    def __init__(self, connection: Connection, table: Table, model: type[T]) -> None:
        self._db = connection
        self._table = table
        self._model = model

    @staticmethod
    def _id(item: T) -> str:
        """The id an item is saved under. A finished-assignment record uses its task's id."""
        item_id: str = item.id  # type: ignore[attr-defined]
        return item_id

    def _columns(self, item: T) -> dict[str, object]:
        """The values saved in a row besides its id. Stores with extra columns add to this."""
        return {"data": to_json(item)}

    def add(self, item: T) -> T:
        """Save a new item. Each id can be used once."""
        if self.has(self._id(item)):
            raise DuplicateIdError(self._id(item))
        self._db.execute(insert(self._table).values(id=self._id(item), **self._columns(item)))
        return item

    def save(self, item: T) -> T:
        """Add the item, or replace the saved one with the same id.

        Unlike add(), this never fails, and doing it twice gives the same result as once.
        A replaced item keeps its place in the list.
        """
        if self.has(self._id(item)):
            return self.replace(item)
        return self.add(item)

    def list(self) -> list[T]:
        """Every saved item, oldest first."""
        rows = self._db.execute(select(self._table.c.data).order_by(self._table.c.seq))
        return [self._model.model_validate_json(data) for data in rows.scalars()]

    def has(self, item_id: str) -> bool:
        """Whether an item with this id is saved."""
        found = self._db.execute(
            select(self._table.c.seq).where(self._table.c.id == item_id)
        ).first()
        return found is not None

    def get(self, item_id: str) -> T:
        """The item with this id."""
        data = self._db.execute(
            select(self._table.c.data).where(self._table.c.id == item_id)
        ).scalar_one_or_none()
        if data is None:
            raise NotFoundError(item_id)
        return self._model.model_validate_json(data)

    def replace(self, item: T) -> T:
        """Save a changed version of an existing item. It keeps its place in the list."""
        result = self._db.execute(
            update(self._table)
            .where(self._table.c.id == self._id(item))
            .values(**self._columns(item))
        )
        if result.rowcount == 0:
            raise NotFoundError(self._id(item))
        return item

    def remove(self, item_id: str) -> None:
        """Delete the item with this id."""
        if not self.discard(item_id):
            raise NotFoundError(item_id)

    def discard(self, item_id: str) -> bool:
        """Delete the item with this id if there is one. Returns whether there was."""
        result = self._db.execute(delete(self._table).where(self._table.c.id == item_id))
        return result.rowcount > 0


class TaskStore(Store[Task]):
    """The to-do list."""


class BlockStore(Store[Block]):
    """The calendar. Also records which task each block belongs to, to find them by task."""

    def _columns(self, item: Block) -> dict[str, object]:
        return {**super()._columns(item), "task_id": item.task_id}

    def remove_for_tasks(self, task_ids: Iterable[str]) -> int:
        """Delete every block that belongs to one of these tasks. Returns how many."""
        ids = list(task_ids)
        if not ids:
            return 0
        result = self._db.execute(delete(self._table).where(self._table.c.task_id.in_(ids)))
        return result.rowcount


class CompletedStore(Store[CompletedRecord]):
    """Finished-assignment records, each saved under its task's id."""

    @staticmethod
    def _id(item: CompletedRecord) -> str:
        return item.task_id


class PrefsStore:
    """Holds the student's preferences: one set, or none if they have not saved any yet."""

    _ROW = 1  # the only row

    def __init__(self, connection: Connection) -> None:
        self._db = connection

    def get(self) -> Prefs | None:
        """The saved preferences, or None if nothing has been saved."""
        data = self._db.execute(
            select(prefs_table.c.data).where(prefs_table.c.id == self._ROW)
        ).scalar_one_or_none()
        return None if data is None else Prefs.model_validate_json(data)

    def set(self, prefs: Prefs) -> Prefs:
        """Save the preferences, replacing any saved before."""
        data = to_json(prefs)
        result = self._db.execute(
            update(prefs_table).where(prefs_table.c.id == self._ROW).values(data=data)
        )
        if result.rowcount == 0:
            self._db.execute(insert(prefs_table).values(id=self._ROW, data=data))
        return prefs


# scope="function": the transaction ends (is saved, or undone) as soon as the endpoint
# returns, before the answer is sent. So the web app is never told something was saved
# when saving it failed.
Db = Annotated[Connection, Depends(get_connection, scope="function")]


def get_task_store(db: Db) -> TaskStore:
    """Gives an endpoint the task store. FastAPI calls this for each request."""
    return TaskStore(db, tasks_table, Task)


def get_block_store(db: Db) -> BlockStore:
    """Gives an endpoint the block store. FastAPI calls this for each request."""
    return BlockStore(db, blocks_table, Block)


def get_completed_store(db: Db) -> CompletedStore:
    """Gives an endpoint the finished-assignment records. FastAPI calls this for each request."""
    return CompletedStore(db, completed_table, CompletedRecord)


def get_prefs_store(db: Db) -> PrefsStore:
    """Gives an endpoint the preferences store. FastAPI calls this for each request."""
    return PrefsStore(db)
