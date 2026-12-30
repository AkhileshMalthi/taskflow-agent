import json
from datetime import UTC, date, datetime

import pytest
from pydantic_ai import models
from pydantic_ai.exceptions import UnexpectedModelBehavior
from pydantic_ai.messages import ModelResponse, TextPart
from pydantic_ai.models.function import FunctionModel

from taskflow.adapters.pydantic_ai_extractor import PydanticAiExtractor
from taskflow.core.models import (
    ChangeTask,
    Message,
    NewTask,
    RejectTask,
    Task,
    TaskDetails,
    TaskState,
)

models.ALLOW_MODEL_REQUESTS = False

DETAILS = {
    "title": "Fix the login bug",
    "description": "Users cannot sign in",
    "assignee": "ravi",
    "due_date": "2027-01-08",
}
CORE_DETAILS = TaskDetails(**DETAILS)
NOTHING = {"new_tasks": [], "changed_tasks": [], "rejected_tasks": []}

KNOWN_TASK = Task(
    id="3f9c-real-id",
    discussion_id="discussion-1",
    details=CORE_DETAILS,
    state=TaskState.WAITING,
)


def message(text, author="asha"):
    return Message(
        id=text,
        discussion_id="discussion-1",
        author=author,
        text=text,
        sent_at=datetime(2027, 1, 4, 10, 30, tzinfo=UTC),
    )


class ScriptedModel:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def extractor(self):
        return PydanticAiExtractor(FunctionModel(self._respond))

    def _respond(self, messages, info):
        self.prompts.append(messages[-1].parts[-1].content)
        return ModelResponse(parts=[TextPart(self.reply)])


def scripted(**parts):
    return ScriptedModel(json.dumps(NOTHING | parts))


def test_reply_becomes_core_changes_with_real_task_ids():
    model = scripted(
        new_tasks=[DETAILS],
        changed_tasks=[DETAILS | {"task": "T1", "ready_for_approval": True}],
        rejected_tasks=["T1"],
    )

    changes = model.extractor().extract([], [message("hello")], [KNOWN_TASK])

    assert changes == [
        NewTask(details=CORE_DETAILS),
        ChangeTask(
            task_id="3f9c-real-id", details=CORE_DETAILS, ready_for_approval=True
        ),
        RejectTask(task_id="3f9c-real-id"),
    ]


def test_unknown_task_label_is_passed_on_for_the_core_to_skip():
    model = scripted(rejected_tasks=["T9"])

    changes = model.extractor().extract([], [message("drop it")], [KNOWN_TASK])

    assert changes == [RejectTask(task_id="T9")]


def test_prompt_shows_tasks_old_and_new_messages_and_weekdays():
    model = scripted()

    model.extractor().extract(
        [message("old talk")], [message("new talk", author="ravi")], [KNOWN_TASK]
    )

    [prompt] = model.prompts
    assert "T1 (waiting) Fix the login bug" in prompt
    assert "3f9c-real-id" not in prompt
    assert "Monday 2027-01-04 10:30 asha: old talk" in prompt
    assert (
        prompt.index("old talk")
        < prompt.index("New messages")
        < prompt.index("new talk")
    )


def test_model_is_not_called_without_new_messages():
    model = scripted()

    assert model.extractor().extract([message("old talk")], [], []) == []
    assert model.prompts == []


def test_unreadable_reply_is_an_error_and_not_an_empty_result():
    model = ScriptedModel("I could not find anything")

    with pytest.raises(UnexpectedModelBehavior):
        model.extractor().extract([], [message("hello")], [])


def test_relative_date_reply_is_read_as_a_date():
    model = scripted(new_tasks=[DETAILS])

    [change] = model.extractor().extract([], [message("by Friday")], [])

    assert change.details.due_date == date(2027, 1, 8)


@pytest.mark.parametrize("state", [TaskState.DENIED, TaskState.CREATED])
def test_closed_tasks_are_shown_so_they_are_not_proposed_again(state):
    model = scripted()
    closed = KNOWN_TASK.model_copy(update={"state": state})

    model.extractor().extract([], [message("hello")], [closed])

    assert f"T1 ({state}) Fix the login bug" in model.prompts[0]
