from taskflow.core.changes import approver_for
from taskflow.core.models import Discussion, Task
from taskflow.core.ports import ApprovalChannel, TaskTarget
from taskflow.core.rules import mark_created


def request_approvals(
    discussion: Discussion, tasks: list[Task], approvals: ApprovalChannel
) -> None:
    for task in tasks:
        approvals.request_approval(task, approver_for(task, discussion))


def create_in_target(task: Task, target: TaskTarget) -> Task:
    external_id = target.find(task.id) or target.create(task)
    return mark_created(task, external_id)
