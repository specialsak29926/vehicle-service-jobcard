"""Make vehicle_id and advisor_id nullable for customer-level job cards

Revision ID: e5f6g7h8i9j0
Revises: d4e5f6g7h8i9
Create Date: 2026-01-29 11:00:00.000000

For the 3-tier job card system, customer-level job cards are created
from voice conversations before vehicle/advisor verification. These
fields are populated when the dealer processes the job card.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "e5f6g7h8i9j0"
down_revision: Union[str, None] = "d4e5f6g7h8i9"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Make vehicle_id nullable for customer-level job cards
    op.alter_column(
        'job_cards',
        'vehicle_id',
        existing_type=sa.UUID(),
        nullable=True
    )

    # Make advisor_id nullable for customer-created job cards
    op.alter_column(
        'job_cards',
        'advisor_id',
        existing_type=sa.UUID(),
        nullable=True
    )

    # Add customer_id field for linking to customer record
    op.add_column(
        'job_cards',
        sa.Column('customer_id', sa.UUID(), nullable=True)
    )

    # Add foreign key constraint
    op.create_foreign_key(
        'fk_job_cards_customer_id',
        'job_cards',
        'users',
        ['customer_id'],
        ['id']
    )

    # Create index on customer_id for lookups
    op.create_index('ix_job_cards_customer_id', 'job_cards', ['customer_id'])


def downgrade() -> None:
    # Drop index and foreign key
    op.drop_index('ix_job_cards_customer_id', table_name='job_cards')
    op.drop_constraint('fk_job_cards_customer_id', 'job_cards', type_='foreignkey')
    op.drop_column('job_cards', 'customer_id')

    # Make vehicle_id NOT NULL again (requires data migration if NULLs exist)
    op.alter_column(
        'job_cards',
        'vehicle_id',
        existing_type=sa.UUID(),
        nullable=False
    )

    # Make advisor_id NOT NULL again
    op.alter_column(
        'job_cards',
        'advisor_id',
        existing_type=sa.UUID(),
        nullable=False
    )
