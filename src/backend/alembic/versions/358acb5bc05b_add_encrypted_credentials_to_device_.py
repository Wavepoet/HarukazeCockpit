"""add encrypted_credentials to device_assets

Revision ID: 358acb5bc05b
Revises: 72ca41372949
Create Date: 2026-10-15 11:51:27.998632

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '358acb5bc05b'
down_revision: Union[str, Sequence[str], None] = '72ca41372949'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        'device_assets',
        sa.Column(
            'encrypted_credentials',
            sa.Text(),
            nullable=True,
            comment='Local AES-256-GCM encrypted backup of credentials for self-healing',
        ),
    )


def downgrade() -> None:
    op.drop_column('device_assets', 'encrypted_credentials')
