"""create_users_and_system_settings_tables

Revision ID: 6ae3d4edc89e
Revises: 358acb5bc05b
Create Date: 2026-10-20 10:44:24.108990

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '6ae3d4edc89e'
down_revision: Union[str, Sequence[str], None] = '358acb5bc05b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'users',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('username', sa.String(length=64), nullable=False, comment='Unique user login name'),
        sa.Column('hashed_password', sa.String(length=255), nullable=False, comment='Salted hashed password (Argon2id/Bcrypt)'),
        sa.Column('role', sa.String(length=20), server_default='operator', nullable=False, comment='Role: admin or operator'),
        sa.Column('is_active', sa.Boolean(), server_default=sa.true(), nullable=False, comment='Whether user account is active'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_users_id'), 'users', ['id'], unique=False)
    op.create_index(op.f('ix_users_username'), 'users', ['username'], unique=True)
    op.create_index(op.f('ix_users_role'), 'users', ['role'], unique=False)

    op.create_table(
        'system_settings',
        sa.Column('key', sa.String(length=128), nullable=False, comment='Setting key identifier'),
        sa.Column('value', sa.Text(), server_default='', nullable=False, comment='Setting value string or JSON'),
        sa.Column('description', sa.String(length=255), nullable=True, comment='Description of the setting'),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('key'),
    )
    op.create_index(op.f('ix_system_settings_key'), 'system_settings', ['key'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_system_settings_key'), table_name='system_settings')
    op.drop_table('system_settings')
    op.drop_index(op.f('ix_users_role'), table_name='users')
    op.drop_index(op.f('ix_users_username'), table_name='users')
    op.drop_index(op.f('ix_users_id'), table_name='users')
    op.drop_table('users')
