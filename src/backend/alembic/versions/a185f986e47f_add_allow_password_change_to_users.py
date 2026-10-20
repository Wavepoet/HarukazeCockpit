"""add_allow_password_change_to_users

Revision ID: a185f986e47f
Revises: 6ae3d4edc89e
Create Date: 2026-10-20 14:45:02.282495

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'a185f986e47f'
down_revision: Union[str, Sequence[str], None] = '6ae3d4edc89e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        'users',
        sa.Column(
            'allow_password_change',
            sa.Boolean(),
            nullable=False,
            server_default=sa.text('true'),
            comment='Whether this specific user is allowed to change their password (like Windows User Cannot Change Password)',
        ),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column('users', 'allow_password_change')
