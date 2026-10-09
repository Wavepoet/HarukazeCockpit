"""add_inspection_profiles_and_snapshots

Revision ID: d8e2b3c4d5e6
Revises: c7f1a28d4e90
Create Date: 2026-10-09 14:30:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "d8e2b3c4d5e6"
down_revision: str | Sequence[str] | None = "c7f1a28d4e90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema: create inspection_profiles and device_snapshots, add column to device_assets."""
    # 1. Inspection Profiles
    op.create_table(
        "inspection_profiles",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False, comment="Unique profile name"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "target_platform",
            sa.String(length=64),
            server_default="generic",
            nullable=False,
            comment="Platform target",
        ),
        sa.Column(
            "is_builtin",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
            comment="Whether builtin",
        ),
        sa.Column(
            "commands",
            sa.JSON(),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
            comment="Command specs",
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
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_inspection_profiles_id"), "inspection_profiles", ["id"], unique=False)
    op.create_index(op.f("ix_inspection_profiles_name"), "inspection_profiles", ["name"], unique=True)
    op.create_index(
        op.f("ix_inspection_profiles_target_platform"),
        "inspection_profiles",
        ["target_platform"],
        unique=False,
    )

    # 2. Add inspection_profile_id to device_assets
    op.add_column(
        "device_assets",
        sa.Column(
            "inspection_profile_id",
            sa.Integer(),
            sa.ForeignKey("inspection_profiles.id", ondelete="SET NULL"),
            nullable=True,
            comment="Associated inspection profile ID",
        ),
    )
    op.create_index(
        op.f("ix_device_assets_inspection_profile_id"),
        "device_assets",
        ["inspection_profile_id"],
        unique=False,
    )

    # 3. Device Snapshots Table
    op.create_table(
        "device_snapshots",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("trace_id", sa.String(length=128), nullable=False, comment="Workflow trace ID"),
        sa.Column("device_id", sa.Integer(), nullable=False, comment="Target device asset ID"),
        sa.Column("profile_id", sa.Integer(), nullable=True, comment="Inspection profile ID"),
        sa.Column("status", sa.String(length=32), server_default="COLLECTED", nullable=False),
        sa.Column("phase", sa.String(length=32), server_default="PRE_CHECK", nullable=False),
        sa.Column("sha256_hash", sa.String(length=64), nullable=False),
        sa.Column("file_path", sa.String(length=255), nullable=False),
        sa.Column("duration_ms", sa.Float(), server_default="0.0", nullable=False),
        sa.Column("commands_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column(
            "extra_metadata",
            sa.JSON(),
            server_default=sa.text("'{}'::jsonb"),
            nullable=True,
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
        sa.ForeignKeyConstraint(["profile_id"], ["inspection_profiles.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_device_snapshots_id"), "device_snapshots", ["id"], unique=False)
    op.create_index(op.f("ix_device_snapshots_trace_id"), "device_snapshots", ["trace_id"], unique=False)
    op.create_index(op.f("ix_device_snapshots_device_id"), "device_snapshots", ["device_id"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("device_snapshots")
    op.drop_index(op.f("ix_device_assets_inspection_profile_id"), table_name="device_assets")
    op.drop_column("device_assets", "inspection_profile_id")
    op.drop_table("inspection_profiles")
