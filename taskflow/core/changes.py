from taskflow.core import rules
from taskflow.core.models import (
    ChangeTask,
    Discussion,
    NewTask,
    Record,
    Task,
    TaskChange,
    TaskState,
)


class SkippedChange(Record):
    change: TaskChange
    reason: str


class Outcome(Record):
    changed: list[Task]
    to_ask: list[Task]
    skipped: list[SkippedChange]


def apply_changes(
    discussion: Discussion,
    tasks: list[Task],
    changes: list[TaskChange],
    approval_required: bool,
) -> Outcome:
    tasks_by_id = {task.id: task for task in tasks}
    changed_by_id: dict[str, Task] = {}
    skipped = []

    for change in changes:
        try:
            result = _apply(discussion, tasks_by_id, change, approval_required)
        except rules.InvalidMoveError as problem:
            skipped.append(SkippedChange(change=change, reason=str(problem)))
            continue
        if result != tasks_by_id.get(result.id):
            tasks_by_id[result.id] = changed_by_id[result.id] = result

    changed = list(changed_by_id.values())
    to_ask = [task for task in changed if task.state == TaskState.APPROVAL]
    return Outcome(changed=changed, to_ask=to_ask, skipped=skipped)


def approver_for(task: Task, discussion: Discussion) -> str:
    return task.details.assignee or discussion.started_by


def _apply(
    discussion: Discussion,
    tasks_by_id: dict[str, Task],
    change: TaskChange,
    approval_required: bool,
) -> Task:
    if isinstance(change, NewTask):
        return rules.new_task(discussion.id, change.details, approval_required)

    task = tasks_by_id.get(change.task_id)
    if task is None:
        raise rules.InvalidMoveError(f"Unknown task {change.task_id}")
    if isinstance(change, ChangeTask):
        return rules.change(task, change.details, change.ready_for_approval)
    return rules.reject(task)
