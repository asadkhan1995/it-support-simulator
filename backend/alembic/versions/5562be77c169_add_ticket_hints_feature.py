"""add ticket hints feature

Revision ID: 5562be77c169
Revises: 6de24c6172d0
Create Date: 2026-07-15 19:39:53.429604

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision: str = '5562be77c169'
down_revision: Union[str, None] = '6de24c6172d0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('tickets', sa.Column('hints_used', sa.Integer(), nullable=False, server_default='0'))
    op.create_table(
        'ticket_hints',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('ticket_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tickets.id'), nullable=False),
        sa.Column('hint_number', sa.Integer(), nullable=False),
        sa.Column('hint_text', sa.Text(), nullable=False),
        sa.Column('points_cost', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('ticket_hints')
    op.drop_column('tickets', 'hints_used')