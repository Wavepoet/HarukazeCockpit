"""init_core_tables

Revision ID: b5c991cacb00
Revises:
Create Date: 2026-09-24 00:49:47.640620

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "b5c991cacb00"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema: create device_assets, security_rules, and command_audit_logs."""
    # 1. Device Assets Table
    op.create_table(
        "device_assets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "name", sa.String(length=128), nullable=False, comment="Unique device name or alias"
        ),
        sa.Column(
            "ip_address",
            sa.String(length=64),
            nullable=False,
            comment="IPv4 or IPv6 management address",
        ),
        sa.Column(
            "port",
            sa.Integer(),
            server_default="22",
            nullable=False,
            comment="Management port (SSH/NETCONF)",
        ),
        sa.Column(
            "category",
            sa.String(length=32),
            server_default="server",
            nullable=False,
            comment="Asset category: server or network",
        ),
        sa.Column(
            "platform",
            sa.String(length=64),
            nullable=False,
            comment="Platform/OS: ubuntu, debian, cisco_ios, etc.",
        ),
        sa.Column(
            "auth_type",
            sa.String(length=32),
            server_default="private_key",
            nullable=False,
            comment="Authentication method",
        ),
        sa.Column(
            "credential_ref",
            sa.String(length=255),
            nullable=False,
            comment="OpenBao vault path reference",
        ),
        sa.Column(
            "status",
            sa.String(length=32),
            server_default="offline",
            nullable=False,
            comment="Status: online, offline, maintenance",
        ),
        sa.Column("description", sa.Text(), nullable=True, comment="Human-readable notes"),
        sa.Column("extra_metadata", sa.JSON(), nullable=True, comment="Extended custom attributes"),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_device_assets_id"), "device_assets", ["id"], unique=False)
    op.create_index(op.f("ix_device_assets_name"), "device_assets", ["name"], unique=True)
    op.create_index(
        op.f("ix_device_assets_ip_address"), "device_assets", ["ip_address"], unique=False
    )
    op.create_index(op.f("ix_device_assets_category"), "device_assets", ["category"], unique=False)
    op.create_index(op.f("ix_device_assets_platform"), "device_assets", ["platform"], unique=False)
    op.create_index(op.f("ix_device_assets_status"), "device_assets", ["status"], unique=False)

    # 2. Security Rules Table
    op.create_table(
        "security_rules",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "rule_id", sa.String(length=64), nullable=False, comment="Global unique rule code"
        ),
        sa.Column(
            "layer", sa.String(length=32), nullable=False, comment="Defense layer: command or code"
        ),
        sa.Column(
            "name", sa.String(length=128), nullable=False, comment="Human-readable rule name"
        ),
        sa.Column(
            "target_category",
            sa.String(length=32),
            server_default="all",
            nullable=False,
            comment="Target category: server, network, all",
        ),
        sa.Column("target_platforms", sa.JSON(), nullable=False, comment="Target platforms array"),
        sa.Column("env_scope", sa.JSON(), nullable=False, comment="Effective environments array"),
        sa.Column(
            "pattern_type",
            sa.String(length=32),
            server_default="regex",
            nullable=False,
            comment="Matching algorithm",
        ),
        sa.Column("pattern", sa.Text(), nullable=False, comment="Matching pattern string"),
        sa.Column(
            "action",
            sa.String(length=32),
            server_default="REQUIRE_APPROVAL",
            nullable=False,
            comment="Verdict action",
        ),
        sa.Column(
            "risk_level",
            sa.String(length=32),
            server_default="HIGH",
            nullable=False,
            comment="Risk rating",
        ),
        sa.Column(
            "enabled",
            sa.Boolean(),
            server_default="true",
            nullable=False,
            comment="Rule enablement toggle",
        ),
        sa.Column(
            "reason", sa.Text(), nullable=False, comment="Explanation and remediation guidance"
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_security_rules_id"), "security_rules", ["id"], unique=False)
    op.create_index(op.f("ix_security_rules_rule_id"), "security_rules", ["rule_id"], unique=True)
    op.create_index(op.f("ix_security_rules_layer"), "security_rules", ["layer"], unique=False)
    op.create_index(
        op.f("ix_security_rules_target_category"),
        "security_rules",
        ["target_category"],
        unique=False,
    )
    op.create_index(
        op.f("ix_security_rules_risk_level"), "security_rules", ["risk_level"], unique=False
    )
    op.create_index(op.f("ix_security_rules_enabled"), "security_rules", ["enabled"], unique=False)

    # 3. Command Audit Logs Table
    op.create_table(
        "command_audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column(
            "trace_id",
            sa.String(length=128),
            nullable=True,
            comment="Temporal workflow execution ID or distributed trace ID",
        ),
        sa.Column(
            "device_id", sa.Integer(), nullable=True, comment="Associated device asset foreign key"
        ),
        sa.Column(
            "operator",
            sa.String(length=64),
            nullable=False,
            comment="Operator username or Agent persona",
        ),
        sa.Column("command", sa.Text(), nullable=False, comment="Executed command line string"),
        sa.Column(
            "matched_rule_id",
            sa.String(length=64),
            nullable=True,
            comment="Matched security rule ID",
        ),
        sa.Column(
            "judgment_action",
            sa.String(length=32),
            server_default="ALLOW",
            nullable=False,
            comment="Rule decision action",
        ),
        sa.Column("exit_code", sa.Integer(), nullable=True, comment="Command exit status code"),
        sa.Column(
            "duration_ms", sa.Integer(), nullable=True, comment="Execution duration in milliseconds"
        ),
        sa.Column(
            "log_file_path",
            sa.String(length=512),
            nullable=True,
            comment="Raw PTY output path under data/logs/",
        ),
        sa.Column(
            "output_snippet",
            sa.Text(),
            nullable=True,
            comment="Preview snippet of stdout or error output",
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["device_id"], ["device_assets.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_command_audit_logs_id"), "command_audit_logs", ["id"], unique=False)
    op.create_index(
        op.f("ix_command_audit_logs_trace_id"), "command_audit_logs", ["trace_id"], unique=False
    )
    op.create_index(
        op.f("ix_command_audit_logs_device_id"), "command_audit_logs", ["device_id"], unique=False
    )
    op.create_index(
        op.f("ix_command_audit_logs_operator"), "command_audit_logs", ["operator"], unique=False
    )
    op.create_index(
        op.f("ix_command_audit_logs_matched_rule_id"),
        "command_audit_logs",
        ["matched_rule_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema: drop command_audit_logs, security_rules, and device_assets."""
    op.drop_table("command_audit_logs")
    op.drop_table("security_rules")
    op.drop_table("device_assets")
