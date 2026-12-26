from collections.abc import Callable
from typing import Protocol

from taskflow.core.models import Message, Task, TaskChange


class MessageSource(Protocol):
    def start(self, on_message: Callable[[Message], None]) -> None: ...


class TaskExtractor(Protocol):
    def extract(
        self,
        earlier_messages: list[Message],
        new_messages: list[Message],
        known_tasks: list[Task],
    ) -> list[TaskChange]: ...


class ApprovalChannel(Protocol):
    def request_approval(self, task: Task, approver: str) -> None:
        """Only sends the request: the answer arrives later through rules.decide."""


class TaskTarget(Protocol):
    def find(self, task_id: str) -> str | None: ...

    def create(self, task: Task) -> str: ...
