"""Create discussions, messages and tasks"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table(
        "discussions",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("started_by", sa.Text, nullable=False),
    )
    op.create_table(
        "messages",
        sa.Column(
            "discussion_id", sa.Text, sa.ForeignKey("discussions.id"), primary_key=True
        ),
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column("author", sa.Text, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "tasks",
        sa.Column("id", sa.Text, primary_key=True),
        sa.Column(
            "discussion_id", sa.Text, sa.ForeignKey("discussions.id"), nullable=False
        ),
        sa.Column("title", sa.Text, nullable=False),
        sa.Column("description", sa.Text, nullable=False),
        sa.Column("assignee", sa.Text),
        sa.Column("due_date", sa.Date),
        sa.Column("state", sa.Text, nullable=False),
        sa.Column("external_id", sa.Text),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "state IN ('approval', 'waiting', 'accepted', 'denied', 'created', 'failed')",
            name="tasks_state_is_known",
        ),
    )
    op.create_index("ix_tasks_discussion_id", "tasks", ["discussion_id"])
    op.create_index("ix_tasks_state", "tasks", ["state"])


def downgrade() -> None:
    op.drop_table("tasks")
    op.drop_table("messages")
    op.drop_table("discussions")
