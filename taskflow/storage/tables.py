from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    ForeignKey,
    MetaData,
    Table,
    Text,
    func,
)

from taskflow.core.models import TaskState

metadata = MetaData()

discussions = Table(
    "discussions",
    metadata,
    Column("id", Text, primary_key=True),
    Column("started_by", Text, nullable=False),
)

messages = Table(
    "messages",
    metadata,
    Column("discussion_id", ForeignKey("discussions.id"), primary_key=True),
    Column("id", Text, primary_key=True),
    Column("author", Text, nullable=False),
    Column("text", Text, nullable=False),
    Column("sent_at", DateTime(timezone=True), nullable=False),
)

allowed_states = ", ".join(f"'{state.value}'" for state in TaskState)

tasks = Table(
    "tasks",
    metadata,
    Column("id", Text, primary_key=True),
    Column("discussion_id", ForeignKey("discussions.id"), nullable=False, index=True),
    Column("title", Text, nullable=False),
    Column("description", Text, nullable=False),
    Column("assignee", Text),
    Column("due_date", Date),
    Column("state", Text, nullable=False, index=True),
    Column("external_id", Text),
    Column(
        "created_at", DateTime(timezone=True), nullable=False, server_default=func.now()
    ),
    CheckConstraint(f"state IN ({allowed_states})", name="tasks_state_is_known"),
)
