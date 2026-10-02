"""create_change_runs_table

Revision ID: c7f1a28d4e90
Revises: b5c991cacb00
Create Date: 2026-10-01 13:20:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7f1a28d4e90"
down_revision: str | Sequence[str] | None = "b5c991cacb00"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema: create change_runs table."""
    op.create_table(
        "change_runs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "trace_id",
            sa.String(length=128),
            nullable=False,
            comment="Unique distributed trace ID and Temporal workflow ID",
        ),
        sa.Column(
            "device_id",
            sa.Integer(),
            nullable=False,
            comment="Target device asset foreign key",
        ),
        sa.Column(
            "operator",
            sa.String(length=64),
            nullable=False,
            comment="Operator username or Agent identity",
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="INIT",
            nullable=False,
            comment="Lifecycle status matching WorkflowStatus",
        ),
        sa.Column(
            "current_step",
            sa.String(length=64),
            server_default="init",
            nullable=False,
            comment="Current execution step name",
        ),
        sa.Column(
            "progress",
            sa.SmallInteger(),
            server_default="0",
            nullable=False,
            comment="Progress percentage (0-100)",
        ),
        sa.Column(
            "commands_count",
            sa.Integer(),
            server_default="0",
            nullable=False,
            comment="Total number of commands to execute",
        ),
        sa.Column(
            "snapshot_diff_ref",
            sa.String(length=255),
            nullable=True,
            comment="Relative path or SHA-256 hash reference to pre/post snapshot diff",
        ),
        sa.Column(
            "log_file_path",
            sa.String(length=255),
            nullable=True,
            comment="Disk path to terminal execution session log",
        ),
        sa.Column(
            "error_summary",
            sa.Text(),
            nullable=True,
            comment="Short summary of error if workflow failed or was blocked",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["device_id"], ["device_assets.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_change_runs_id"), "change_runs", ["id"], unique=False)
    op.create_index(op.f("ix_change_runs_trace_id"), "change_runs", ["trace_id"], unique=True)
    op.create_index(op.f("ix_change_runs_device_id"), "change_runs", ["device_id"], unique=False)
    op.create_index(op.f("ix_change_runs_operator"), "change_runs", ["operator"], unique=False)
    op.create_index(op.f("ix_change_runs_status"), "change_runs", ["status"], unique=False)
    op.create_index(
        "ix_change_runs_status_created",
        "change_runs",
        ["status", "created_at"],
        unique=False,
    )
    op.create_index(
        "ix_change_runs_device_created",
        "change_runs",
        ["device_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema: drop change_runs table."""
    op.drop_table("change_runs")
