from taskflow.core.models import Task, TaskDetails


def details(title="Fix the login bug", assignee=None):
    return TaskDetails(title=title, assignee=assignee)


def task_in(state, task_id="task-1", assignee=None):
    return Task(
        id=task_id,
        discussion_id="discussion-1",
        details=details(assignee=assignee),
        state=state,
    )
