from uuid import uuid4

from taskflow.core.models import Decision, Task, TaskDetails, TaskState

OPEN_STATES = {TaskState.APPROVAL, TaskState.WAITING}

STATE_AFTER_DECISION = {
    Decision.YES: TaskState.ACCEPTED,
    Decision.NO: TaskState.DENIED,
    Decision.WAIT: TaskState.WAITING,
}


class InvalidMoveError(Exception):
    pass


def new_task(discussion_id: str, details: TaskDetails, approval_required: bool) -> Task:
    state = TaskState.APPROVAL if approval_required else TaskState.ACCEPTED
    return Task(
        id=str(uuid4()), discussion_id=discussion_id, details=details, state=state
    )


def decide(task: Task, decision: Decision) -> Task:
    _require_state(task, OPEN_STATES)
    return _moved(task, state=STATE_AFTER_DECISION[decision])


def change(task: Task, details: TaskDetails, ready_for_approval: bool) -> Task:
    _require_state(task, OPEN_STATES)
    state = TaskState.APPROVAL if ready_for_approval else task.state
    return _moved(task, state=state, details=details)


def reject(task: Task) -> Task:
    _require_state(task, OPEN_STATES)
    return _moved(task, state=TaskState.DENIED)


def mark_created(task: Task, external_id: str) -> Task:
    _require_state(task, {TaskState.ACCEPTED})
    return _moved(task, state=TaskState.CREATED, external_id=external_id)


def mark_failed(task: Task) -> Task:
    _require_state(task, {TaskState.ACCEPTED})
    return _moved(task, state=TaskState.FAILED)


def _require_state(task: Task, allowed: set[TaskState]) -> None:
    if task.state not in allowed:
        raise InvalidMoveError(f"Task {task.id} is {task.state}")


def _moved(task: Task, **updates) -> Task:
    return task.model_copy(update=updates)
