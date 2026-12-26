from datetime import UTC, datetime

from taskflow.core.changes import apply_changes
from taskflow.core.flow import create_in_target, request_approvals
from taskflow.core.models import (
    Decision,
    Discussion,
    Message,
    NewTask,
    TaskState,
)
from taskflow.core.rules import decide

from .builders import details, task_in
from .fakes import FakeApprovalChannel, FakeExtractor, FakeSource, FakeTarget

DISCUSSION = Discussion(id="discussion-1", started_by="asha")


def test_discussion_becomes_a_created_task():
    message = Message(
        id="message-1",
        discussion_id=DISCUSSION.id,
        author="asha",
        text="Ravi, please fix the login bug",
        sent_at=datetime.now(UTC),
    )
    received = []
    FakeSource([message]).start(received.append)
    approvals = FakeApprovalChannel()
    extractor = FakeExtractor([NewTask(details=details(assignee="ravi"))])
    target = FakeTarget()

    changes = extractor.extract([], received, [])
    outcome = apply_changes(DISCUSSION, [], changes, approval_required=True)
    request_approvals(DISCUSSION, outcome.to_ask, approvals)
    [task] = outcome.changed
    created = create_in_target(decide(task, Decision.YES), target)

    assert approvals.requests == [(task.id, "ravi")]
    assert created.state == TaskState.CREATED
    assert target.items == {task.id: created.external_id}


def test_retry_after_a_lost_reply_does_not_create_a_duplicate():
    task = task_in(TaskState.ACCEPTED)
    target = FakeTarget()
    first_external_id = target.create(task)

    created = create_in_target(task, target)

    assert created.external_id == first_external_id
    assert len(target.items) == 1
