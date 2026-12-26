from collections import Counter

from taskflow.core.models import ChangeTask, NewTask, Task, TaskChange, TaskState

from .examples import Expected


def passes(
    changes: list[TaskChange], known_tasks: list[Task], expected: list[Expected]
) -> bool:
    tasks = {task.id: task for task in known_tasks}
    actual = [
        _summary(change, tasks)
        for change in changes
        if not _does_nothing(change, tasks)
    ]
    return Counter(actual) == Counter(expected)


def _does_nothing(change: TaskChange, tasks: dict[str, Task]) -> bool:
    return (
        isinstance(change, ChangeTask)
        and change.task_id in tasks
        and change.details == tasks[change.task_id].details
        and not change.ready_for_approval
    )


def _summary(change: TaskChange, tasks: dict[str, Task]) -> Expected:
    if isinstance(change, NewTask):
        details = change.details
        return Expected("new", None, _name(details.assignee), details.due_date)
    if isinstance(change, ChangeTask):
        task = tasks.get(change.task_id)
        was_waiting = task is not None and task.state == TaskState.WAITING
        return Expected(
            "change",
            change.task_id,
            _name(change.details.assignee),
            change.details.due_date,
            change.ready_for_approval and was_waiting,
        )
    return Expected("reject", change.task_id)


def _name(assignee: str | None) -> str | None:
    return assignee.lower() if assignee else None
