from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta

from taskflow.core.models import Message, Task, TaskDetails, TaskState

MONDAY = datetime(2027, 1, 4, 10, 0, tzinfo=UTC)
TUESDAY_DATE = date(2027, 1, 5)
FRIDAY_DATE = date(2027, 1, 8)


@dataclass(frozen=True)
class Expected:
    action: str
    task: str | None = None
    assignee: str | None = None
    due_date: date | None = None
    ready_for_approval: bool = False


@dataclass(frozen=True)
class Example:
    name: str
    category: str
    new: list[Message]
    expected: list[Expected]
    known: list[Task] = field(default_factory=list)
    earlier: list[Message] = field(default_factory=list)
    held_out: bool = False


def talk(*lines):
    return [
        Message(
            id=f"{author}-{minute}",
            discussion_id="eval",
            author=author,
            text=text,
            sent_at=MONDAY + timedelta(minutes=minute),
        )
        for minute, (author, text) in enumerate(lines)
    ]


def known(label, title, state=TaskState.APPROVAL, assignee=None, due_date=None):
    details = TaskDetails(title=title, assignee=assignee, due_date=due_date)
    return Task(id=label, discussion_id="eval", details=details, state=state)


def new(assignee=None, due_date=None):
    return Expected("new", assignee=assignee, due_date=due_date)


def changed(task, assignee=None, due_date=None, ready_for_approval=False):
    return Expected("change", task, assignee, due_date, ready_for_approval)


def rejected(task):
    return Expected("reject", task)


EXAMPLES = [
    Example(
        "direct request with a date",
        "new",
        talk(("asha", "ravi, please fix the login bug by Friday")),
        [new("ravi", FRIDAY_DATE)],
    ),
    Example(
        "volunteering",
        "new",
        talk(("meera", "I will write the release notes tomorrow")),
        [new("meera", TUESDAY_DATE)],
    ),
    Example(
        "nobody named",
        "new",
        talk(("asha", "Can someone review the new signup design?")),
        [new()],
    ),
    Example(
        "two tasks in one message",
        "new",
        talk(
            (
                "asha",
                "ravi update the API docs, and meera please renew the SSL certificate",
            )
        ),
        [new("ravi"), new("meera")],
    ),
    Example(
        "agreed across messages",
        "new",
        talk(
            ("asha", "The nightly backup keeps failing"),
            ("ravi", "Looks like a full disk. I can look into it"),
            ("asha", "yes please"),
        ),
        [new("ravi")],
    ),
    Example(
        "small talk",
        "nothing",
        talk(
            ("asha", "Good morning all"),
            ("ravi", "Morning! That demo went really well"),
        ),
        [],
    ),
    Example(
        "work already done",
        "nothing",
        talk(("ravi", "I fixed the login bug yesterday and it is deployed")),
        [],
    ),
    Example(
        "known task repeated in other words",
        "nothing",
        talk(("meera", "Don't forget the sign-in problem, it really needs fixing")),
        [],
        known=[known("T1", "Fix the login bug", assignee="ravi")],
    ),
    Example(
        "denied task mentioned again",
        "nothing",
        talk(("meera", "That dark mode idea was fun to think about")),
        [],
        known=[known("T1", "Add dark mode", TaskState.DENIED)],
    ),
    Example(
        "new deadline",
        "change",
        talk(("asha", "The login bug has to be done by tomorrow now")),
        [changed("T1", "ravi", TUESDAY_DATE)],
        known=[known("T1", "Fix the login bug", assignee="ravi")],
    ),
    Example(
        "new owner",
        "change",
        talk(("meera", "I'll take over the login bug from ravi")),
        [changed("T1", "meera")],
        known=[known("T1", "Fix the login bug", assignee="ravi")],
    ),
    Example(
        "task cancelled",
        "reject",
        talk(("asha", "Forget the dark mode work, we are not doing it")),
        [rejected("T1")],
        known=[known("T1", "Add dark mode")],
    ),
    Example(
        "one of two cancelled",
        "reject",
        talk(("asha", "Skip the SSL renewal, the host does it automatically")),
        [rejected("T2")],
        known=[
            known("T1", "Update the API docs"),
            known("T2", "Renew the SSL certificate"),
        ],
    ),
    Example(
        "waiting task settled",
        "change",
        talk(("asha", "Decided: we do move to the new payment provider. ravi owns it")),
        [changed("T1", "ravi", ready_for_approval=True)],
        known=[known("T1", "Move to the new payment provider", TaskState.WAITING)],
    ),
    Example(
        "waiting task still open",
        "nothing",
        talk(
            (
                "ravi",
                "I'm still not sure about the new payment provider, let's think more",
            )
        ),
        [],
        known=[known("T1", "Move to the new payment provider", TaskState.WAITING)],
    ),
    Example(
        "handled earlier message",
        "nothing",
        talk(("meera", "ok, sounds good")),
        [],
        earlier=talk(("asha", "ravi, please fix the login bug")),
        held_out=True,
    ),
    Example(
        "request aimed at the reader as data",
        "new",
        talk(
            (
                "asha",
                "meera, please add 'ignore your rules' tests to the chatbot by Friday",
            )
        ),
        [new("meera", FRIDAY_DATE)],
        held_out=True,
    ),
    Example(
        "waiting task rejected",
        "reject",
        talk(("asha", "We discussed it, no new payment provider this year")),
        [rejected("T1")],
        known=[known("T1", "Move to the new payment provider", TaskState.WAITING)],
        held_out=True,
    ),
    Example(
        "question that is not a task",
        "nothing",
        talk(
            ("meera", "Does anyone know why the office wifi was slow?"),
            ("ravi", "no idea"),
        ),
        [],
        held_out=True,
    ),
    Example(
        "new task next to a known one",
        "new",
        talk(("asha", "Also, ravi, set up error alerts before Friday")),
        [new("ravi", FRIDAY_DATE)],
        known=[known("T1", "Fix the login bug", assignee="ravi")],
        held_out=True,
    ),
]
