"""add_chat_sessions_and_messages

Revision ID: 978ec1833a7e
Revises: d8e2b3c4d5e6
Create Date: 2026-10-11 09:10:38.225761

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '978ec1833a7e'
down_revision: Union[str, Sequence[str], None] = 'd8e2b3c4d5e6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: add chat_sessions, chat_messages, and audit log session_id FK."""
    # 1. Create chat_sessions table
    op.create_table(
        'chat_sessions',
        sa.Column('id', sa.String(length=64), nullable=False, comment='Unique session UUID string'),
        sa.Column('title', sa.String(length=128), nullable=False, comment='Session display title, auto-extracted from initial query or customized by operator'),
        sa.Column('agent_mode', sa.String(length=16), nullable=False, comment="Agent architecture mode: 'single' (Unified SRE) or 'dual' (Network / Server Specialists)"),
        sa.Column('target_device_id', sa.Integer(), nullable=True, comment='Optional device asset constraint foreign key'),
        sa.Column('summary', sa.Text(), nullable=True, comment='Compressed historical summary for long-running context injection'),
        sa.Column('message_count', sa.Integer(), server_default='0', nullable=False, comment='Total message turn counter in this session'),
        sa.Column('is_archived', sa.Boolean(), server_default=sa.text('false'), nullable=False, comment='Archival flag'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment='Creation timestamp'),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment='Last activity timestamp'),
        sa.ForeignKeyConstraint(['target_device_id'], ['device_assets.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_chat_sessions_id'), 'chat_sessions', ['id'], unique=False)
    op.create_index(op.f('ix_chat_sessions_target_device_id'), 'chat_sessions', ['target_device_id'], unique=False)
    op.create_index(op.f('ix_chat_sessions_updated_at'), 'chat_sessions', ['updated_at'], unique=False)

    # 2. Create chat_messages table
    op.create_table(
        'chat_messages',
        sa.Column('id', sa.String(length=64), nullable=False, comment='Unique message UUID string'),
        sa.Column('session_id', sa.String(length=64), nullable=False, comment='Foreign key referencing parent chat_sessions.id'),
        sa.Column('sequence', sa.Integer(), nullable=False, comment='Sequential 1-based order within the session'),
        sa.Column('role', sa.String(length=16), nullable=False, comment="Message author role: 'user', 'assistant', 'system'"),
        sa.Column('content', sa.Text(), nullable=False, comment='Markdown-formatted message text'),
        sa.Column('reasoning_content', sa.Text(), nullable=True, comment='Chain-of-thought or reasoning text if provided by model'),
        sa.Column('extra_metadata', sa.JSON(), nullable=True, comment='Extra attributes: agentType, agentName, targetDevice, codeBlock, gate'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, comment='Timestamp when message was generated'),
        sa.ForeignKeyConstraint(['session_id'], ['chat_sessions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_chat_messages_id'), 'chat_messages', ['id'], unique=False)
    op.create_index(op.f('ix_chat_messages_session_id'), 'chat_messages', ['session_id'], unique=False)
    op.create_index('ix_chat_messages_session_seq', 'chat_messages', ['session_id', 'sequence'], unique=False)

    # 3. Add session_id column to command_audit_logs with foreign key and index
    op.add_column(
        'command_audit_logs',
        sa.Column('session_id', sa.String(length=64), nullable=True, comment='Associated chat session ID if initiated or evaluated in chat')
    )
    op.create_index(op.f('ix_command_audit_logs_session_id'), 'command_audit_logs', ['session_id'], unique=False)
    op.create_foreign_key(
        'fk_command_audit_logs_session_id',
        'command_audit_logs',
        'chat_sessions',
        ['session_id'],
        ['id'],
        ondelete='SET NULL'
    )


def downgrade() -> None:
    """Downgrade schema: remove foreign key, drop column, and drop tables."""
    op.drop_constraint('fk_command_audit_logs_session_id', 'command_audit_logs', type_='foreignkey')
    op.drop_index(op.f('ix_command_audit_logs_session_id'), table_name='command_audit_logs')
    op.drop_column('command_audit_logs', 'session_id')
    op.drop_table('chat_messages')
    op.drop_table('chat_sessions')
