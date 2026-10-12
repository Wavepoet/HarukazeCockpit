"""add_protocol_to_device_assets

Revision ID: 72ca41372949
Revises: 978ec1833a7e
Create Date: 2026-10-12 21:12:25.393281

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '72ca41372949'
down_revision: Union[str, Sequence[str], None] = '978ec1833a7e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema: add protocol column and index to device_assets."""
    op.add_column(
        'device_assets',
        sa.Column('protocol', sa.String(length=32), server_default='ssh', nullable=False)
    )
    op.create_index(
        op.f('ix_device_assets_protocol'),
        'device_assets',
        ['protocol'],
        unique=False
    )


def downgrade() -> None:
    """Downgrade schema: drop protocol index and column from device_assets."""
    op.drop_index(op.f('ix_device_assets_protocol'), table_name='device_assets')
    op.drop_column('device_assets', 'protocol')

