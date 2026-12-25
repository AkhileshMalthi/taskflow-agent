from datetime import UTC, date, datetime, timedelta

import pytest
from alembic import command

from taskflow.core.models import (
    ChangeTask,
    Decision,
    Discussion,
    Message,
    NewTask,
    TaskDetails,
    TaskState,
)
from taskflow.core.rules import InvalidMoveError, mark_created
from taskflow.storage.database import Storage
from taskflow.storage.migrate import alembic_config

DISCUSSION = Discussion(id="discussion-1", started_by="asha")

LOGIN_BUG = TaskDetails(
    title="Fix the login bug",
    description="Users cannot sign in",
    assignee="ravi",
    due_date=date(2027, 1, 4),
)


def message(message_id, minutes=0, discussion_id=DISCUSSION.id):
    return Message(
        id=message_id,
        discussion_id=discussion_id,
        author="asha",
        text="Please fix the login bug",
        sent_at=datetime(2026, 12, 25, 10, tzinfo=UTC) + timedelta(minutes=minutes),
    )


def add_task(storage, approval_required=True):
    storage.add_discussion(DISCUSSION)
    outcome = storage.apply_changes(
        DISCUSSION.id, [NewTask(details=LOGIN_BUG)], approval_required
    )
    return outcome.changed[0]


def create_it(task):
    return mark_created(task, "issue-7")


def test_migrations_match_the_table_definitions(database_url):
    command.check(alembic_config(database_url))


def test_discussion_loads_back(storage):
    storage.add_discussion(DISCUSSION)
    storage.add_discussion(DISCUSSION)

    assert storage.get_discussion(DISCUSSION.id) == DISCUSSION


def test_repeated_message_is_stored_once(storage):
    storage.add_discussion(DISCUSSION)

    assert storage.add_message(message("message-1")) is True
    assert storage.add_message(message("message-1")) is False
    assert storage.recent_messages(DISCUSSION.id, limit=10) == [message("message-1")]


def test_recent_messages_are_the_newest_ones_in_order(storage):
    storage.add_discussion(DISCUSSION)
    for number in (3, 1, 2):
        storage.add_message(message(f"message-{number}", minutes=number))

    recent = storage.recent_messages(DISCUSSION.id, limit=2)

    assert [each.id for each in recent] == ["message-2", "message-3"]


def test_saved_task_loads_back_unchanged(storage, database_url):
    task = add_task(storage)

    reopened = Storage(database_url)

    assert reopened.tasks(DISCUSSION.id) == [task]
    reopened.close()


def test_answer_given_during_extraction_is_not_overwritten(storage):
    task = add_task(storage)
    stale_change = ChangeTask(task_id=task.id, details=TaskDetails(title="Fix signup"))
    storage.decide(task.id, Decision.NO)

    outcome = storage.apply_changes(
        DISCUSSION.id, [stale_change], approval_required=True
    )

    assert [each.change for each in outcome.skipped] == [stale_change]
    assert storage.tasks(DISCUSSION.id)[0].state == TaskState.DENIED


def test_answer_to_an_unknown_task_is_refused(storage):
    with pytest.raises(InvalidMoveError):
        storage.decide("unknown", Decision.YES)


def test_worker_finishes_an_accepted_task(storage):
    add_task(storage, approval_required=False)

    finished = storage.finish_next_accepted_task(create_it)

    assert storage.tasks(DISCUSSION.id) == [finished]
    assert storage.finish_next_accepted_task(create_it) is None


def test_two_workers_never_take_the_same_task(storage, database_url):
    add_task(storage, approval_required=False)
    second_worker = Storage(database_url)
    taken_by_second = []

    def create_while_second_worker_looks(task):
        taken_by_second.append(second_worker.finish_next_accepted_task(create_it))
        return create_it(task)

    storage.finish_next_accepted_task(create_while_second_worker_looks)
    second_worker.close()

    assert taken_by_second == [None]


def test_task_stays_accepted_when_creation_crashes(storage):
    add_task(storage, approval_required=False)

    def crash(task):
        raise ConnectionError("tracker is down")

    with pytest.raises(ConnectionError):
        storage.finish_next_accepted_task(crash)

    assert storage.tasks(DISCUSSION.id)[0].state == TaskState.ACCEPTED
