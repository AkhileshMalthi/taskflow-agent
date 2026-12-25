import pytest

from taskflow.core.models import Decision, TaskState
from taskflow.core.rules import (
    InvalidMoveError,
    change,
    decide,
    mark_created,
    mark_failed,
    new_task,
    reject,
)

from .builders import details, task_in

OPEN_STATES = [TaskState.APPROVAL, TaskState.WAITING]
CLOSED_STATES = [state for state in TaskState if state not in OPEN_STATES]


@pytest.mark.parametrize(
    "approval_required, expected",
    [(True, TaskState.APPROVAL), (False, TaskState.ACCEPTED)],
)
def test_new_task_waits_for_approval_only_when_required(approval_required, expected):
    task = new_task("discussion-1", details(), approval_required)

    assert task.state == expected


def test_new_tasks_get_different_ids():
    first = new_task("discussion-1", details(), approval_required=True)
    second = new_task("discussion-1", details(), approval_required=True)

    assert first.id != second.id


@pytest.mark.parametrize(
    "decision, expected",
    [
        (Decision.YES, TaskState.ACCEPTED),
        (Decision.NO, TaskState.DENIED),
        (Decision.WAIT, TaskState.WAITING),
    ],
)
def test_person_decides_a_task_in_approval(decision, expected):
    assert decide(task_in(TaskState.APPROVAL), decision).state == expected


@pytest.mark.parametrize(
    "decision, expected",
    [
        (Decision.YES, TaskState.ACCEPTED),
        (Decision.NO, TaskState.DENIED),
        (Decision.WAIT, TaskState.WAITING),
    ],
)
def test_person_decides_a_waiting_task(decision, expected):
    assert decide(task_in(TaskState.WAITING), decision).state == expected


@pytest.mark.parametrize("state", CLOSED_STATES)
def test_person_cannot_decide_a_closed_task(state):
    with pytest.raises(InvalidMoveError):
        decide(task_in(state), Decision.YES)


@pytest.mark.parametrize(
    "state, ready_for_approval, expected",
    [
        (TaskState.APPROVAL, False, TaskState.APPROVAL),
        (TaskState.APPROVAL, True, TaskState.APPROVAL),
        (TaskState.WAITING, False, TaskState.WAITING),
        (TaskState.WAITING, True, TaskState.APPROVAL),
    ],
)
def test_discussion_changes_an_open_task(state, ready_for_approval, expected):
    changed = change(task_in(state), details("Fix signup"), ready_for_approval)

    assert changed.state == expected
    assert changed.details.title == "Fix signup"


@pytest.mark.parametrize("state", OPEN_STATES)
def test_discussion_rejects_an_open_task(state):
    assert reject(task_in(state)).state == TaskState.DENIED


@pytest.mark.parametrize("state", CLOSED_STATES)
def test_discussion_cannot_move_a_closed_task(state):
    with pytest.raises(InvalidMoveError):
        change(task_in(state), details(), ready_for_approval=True)
    with pytest.raises(InvalidMoveError):
        reject(task_in(state))


def test_worker_records_the_created_item():
    created = mark_created(task_in(TaskState.ACCEPTED), "issue-7")

    assert created.state == TaskState.CREATED
    assert created.external_id == "issue-7"


def test_worker_records_a_failure():
    assert mark_failed(task_in(TaskState.ACCEPTED)).state == TaskState.FAILED


@pytest.mark.parametrize("state", [s for s in TaskState if s != TaskState.ACCEPTED])
def test_worker_only_finishes_accepted_tasks(state):
    with pytest.raises(InvalidMoveError):
        mark_created(task_in(state), "issue-7")
    with pytest.raises(InvalidMoveError):
        mark_failed(task_in(state))
