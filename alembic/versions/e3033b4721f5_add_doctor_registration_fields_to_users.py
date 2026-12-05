"""add doctor registration fields to users

Revision ID: e3033b4721f5
Revises: 51150fd98bc3
Create Date: 2026-12-04 00:23:19.444956

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'e3033b4721f5'
down_revision: Union[str, Sequence[str], None] = '51150fd98bc3'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('phone', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column('medical_registration_number', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('specialization', sa.String(length=150), nullable=True))
    op.add_column('users', sa.Column('hospital_name', sa.String(length=200), nullable=True))
    op.create_index(op.f('ix_users_medical_registration_number'), 'users', ['medical_registration_number'], unique=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_users_medical_registration_number'), table_name='users')
    op.drop_column('users', 'hospital_name')
    op.drop_column('users', 'specialization')
    op.drop_column('users', 'medical_registration_number')
    op.drop_column('users', 'phone')
