from datetime import date
from enum import StrEnum

from pydantic import AwareDatetime, BaseModel, ConfigDict


class Record(BaseModel):
    model_config = ConfigDict(frozen=True)


class Message(Record):
    id: str
    discussion_id: str
    author: str
    text: str
    sent_at: AwareDatetime


class Discussion(Record):
    id: str
    started_by: str


class TaskState(StrEnum):
    APPROVAL = "approval"
    WAITING = "waiting"
    ACCEPTED = "accepted"
    DENIED = "denied"
    CREATED = "created"
    FAILED = "failed"


class Decision(StrEnum):
    YES = "yes"
    NO = "no"
    WAIT = "wait"


class TaskDetails(Record):
    title: str
    description: str = ""
    assignee: str | None = None
    due_date: date | None = None


class Task(Record):
    id: str
    discussion_id: str
    details: TaskDetails
    state: TaskState
    external_id: str | None = None


class NewTask(Record):
    details: TaskDetails


class ChangeTask(Record):
    task_id: str
    details: TaskDetails
    ready_for_approval: bool = False


class RejectTask(Record):
    task_id: str


TaskChange = NewTask | ChangeTask | RejectTask
