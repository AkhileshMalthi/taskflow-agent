from collections.abc import Callable

from sqlalchemy import Connection, create_engine, select
from sqlalchemy.dialects.postgresql import insert

from taskflow.core import changes, rules
from taskflow.core.models import (
    Decision,
    Discussion,
    Message,
    Task,
    TaskChange,
    TaskDetails,
    TaskState,
)
from taskflow.storage import tables


class Storage:
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)

    def close(self) -> None:
        self.engine.dispose()

    def add_discussion(self, discussion: Discussion) -> None:
        statement = insert(tables.discussions).values(**discussion.model_dump())
        with self.engine.begin() as connection:
            connection.execute(statement.on_conflict_do_nothing())

    def get_discussion(self, discussion_id: str) -> Discussion:
        with self.engine.connect() as connection:
            return _read_discussion(connection, discussion_id)

    def add_message(self, message: Message) -> bool:
        statement = insert(tables.messages).values(**message.model_dump())
        stored = statement.on_conflict_do_nothing().returning(tables.messages.c.id)
        with self.engine.begin() as connection:
            return connection.execute(stored).first() is not None

    def recent_messages(self, discussion_id: str, limit: int) -> list[Message]:
        newest_first = (
            select(tables.messages)
            .where(tables.messages.c.discussion_id == discussion_id)
            .order_by(tables.messages.c.sent_at.desc())
            .limit(limit)
        )
        with self.engine.connect() as connection:
            rows = connection.execute(newest_first).mappings().all()
        return [Message(**row) for row in reversed(rows)]

    def tasks(self, discussion_id: str) -> list[Task]:
        with self.engine.connect() as connection:
            return _read_tasks(connection, _tasks_of(discussion_id))

    def apply_changes(
        self, discussion_id: str, proposed: list[TaskChange], approval_required: bool
    ) -> changes.Outcome:
        with self.engine.begin() as connection:
            discussion = _read_discussion(connection, discussion_id, lock=True)
            current = _read_tasks(
                connection, _tasks_of(discussion_id).with_for_update()
            )
            outcome = changes.apply_changes(
                discussion, current, proposed, approval_required
            )
            for task in outcome.changed:
                _save_task(connection, task)
        return outcome

    def decide(self, task_id: str, decision: Decision) -> Task:
        query = (
            select(tables.tasks).where(tables.tasks.c.id == task_id).with_for_update()
        )
        with self.engine.begin() as connection:
            found = _read_tasks(connection, query)
            if not found:
                raise rules.InvalidMoveError(f"Unknown task {task_id}")
            decided = rules.decide(found[0], decision)
            _save_task(connection, decided)
        return decided

    def finish_next_accepted_task(self, finish: Callable[[Task], Task]) -> Task | None:
        next_unclaimed = (
            select(tables.tasks)
            .where(tables.tasks.c.state == TaskState.ACCEPTED)
            .order_by(tables.tasks.c.created_at)
            .limit(1)
            .with_for_update(skip_locked=True)
        )
        with self.engine.begin() as connection:
            found = _read_tasks(connection, next_unclaimed)
            if not found:
                return None
            finished = finish(found[0])
            _save_task(connection, finished)
        return finished


def _tasks_of(discussion_id: str):
    return (
        select(tables.tasks)
        .where(tables.tasks.c.discussion_id == discussion_id)
        .order_by(tables.tasks.c.created_at, tables.tasks.c.id)
    )


def _read_discussion(
    connection: Connection, discussion_id: str, lock: bool = False
) -> Discussion:
    query = select(tables.discussions).where(tables.discussions.c.id == discussion_id)
    if lock:
        query = query.with_for_update()
    return Discussion(**connection.execute(query).mappings().one())


def _read_tasks(connection: Connection, query) -> list[Task]:
    return [_to_task(row) for row in connection.execute(query).mappings()]


def _to_task(row) -> Task:
    details = TaskDetails(**{name: row[name] for name in TaskDetails.model_fields})
    return Task(
        id=row["id"],
        discussion_id=row["discussion_id"],
        details=details,
        state=row["state"],
        external_id=row["external_id"],
    )


def _save_task(connection: Connection, task: Task) -> None:
    values = task.model_dump(exclude={"details"}) | task.details.model_dump()
    statement = insert(tables.tasks).values(**values)
    connection.execute(
        statement.on_conflict_do_update(index_elements=["id"], set_=values)
    )
