from taskflow.core.changes import apply_changes, approver_for
from taskflow.core.models import ChangeTask, Discussion, NewTask, RejectTask, TaskState

from .builders import details, task_in

DISCUSSION = Discussion(id="discussion-1", started_by="asha")


def apply(tasks, changes, approval_required=True):
    return apply_changes(DISCUSSION, tasks, changes, approval_required)


def test_new_task_is_saved_and_needs_an_approval_request():
    outcome = apply([], [NewTask(details=details())])

    assert [task.state for task in outcome.changed] == [TaskState.APPROVAL]
    assert outcome.to_ask == outcome.changed


def test_new_task_is_accepted_without_asking_when_approval_is_off():
    outcome = apply([], [NewTask(details=details())], approval_required=False)

    assert [task.state for task in outcome.changed] == [TaskState.ACCEPTED]
    assert outcome.to_ask == []


def test_changed_details_in_approval_are_asked_again():
    change = ChangeTask(task_id="task-1", details=details("Fix signup"))

    outcome = apply([task_in(TaskState.APPROVAL)], [change])

    assert [task.details.title for task in outcome.to_ask] == ["Fix signup"]


def test_identical_change_in_approval_does_nothing():
    change = ChangeTask(task_id="task-1", details=details())

    outcome = apply([task_in(TaskState.APPROVAL)], [change])

    assert outcome.changed == []
    assert outcome.to_ask == []


def test_waiting_task_stays_quiet_until_ready():
    change = ChangeTask(task_id="task-1", details=details("Fix signup"))

    outcome = apply([task_in(TaskState.WAITING)], [change])

    assert [task.state for task in outcome.changed] == [TaskState.WAITING]
    assert outcome.to_ask == []


def test_waiting_task_is_asked_again_when_ready():
    change = ChangeTask(task_id="task-1", details=details(), ready_for_approval=True)

    outcome = apply([task_in(TaskState.WAITING)], [change])

    assert [task.state for task in outcome.to_ask] == [TaskState.APPROVAL]


def test_task_changed_and_then_rejected_is_not_asked():
    changes = [
        ChangeTask(task_id="task-1", details=details("Fix signup")),
        RejectTask(task_id="task-1"),
    ]

    outcome = apply([task_in(TaskState.APPROVAL)], changes)

    assert [task.state for task in outcome.changed] == [TaskState.DENIED]
    assert outcome.to_ask == []


def test_bad_proposals_are_skipped_and_good_ones_still_apply():
    changes = [
        RejectTask(task_id="unknown"),
        RejectTask(task_id="task-1"),
        NewTask(details=details("Write docs")),
    ]

    outcome = apply([task_in(TaskState.CREATED)], changes)

    assert [task.details.title for task in outcome.changed] == ["Write docs"]
    assert [skipped.change for skipped in outcome.skipped] == changes[:2]
    assert all(skipped.reason for skipped in outcome.skipped)


def test_assignee_approves():
    assert (
        approver_for(task_in(TaskState.APPROVAL, assignee="ravi"), DISCUSSION) == "ravi"
    )


def test_person_who_added_the_agent_approves_unassigned_tasks():
    assert approver_for(task_in(TaskState.APPROVAL), DISCUSSION) == "asha"
