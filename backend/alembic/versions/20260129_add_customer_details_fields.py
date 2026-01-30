"""Add customer details fields to job cards

Revision ID: d4e5f6g7h8i9
Revises: c3d4e5f6g7h8
Create Date: 2026-01-29 10:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d4e5f6g7h8i9"
down_revision: Union[str, None] = "c3d4e5f6g7h8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # =========================================================================
    # CUSTOMER DETAILS FIELDS (collected from voice conversation)
    # =========================================================================

    # Customer identification
    op.add_column('job_cards', sa.Column('customer_name', sa.String(255), nullable=True))
    op.add_column('job_cards', sa.Column('customer_phone', sa.String(20), nullable=True))
    op.add_column('job_cards', sa.Column('customer_type_collected', sa.String(20), nullable=True))

    # Create index on customer_phone for quick lookups
    op.create_index('ix_job_cards_customer_phone', 'job_cards', ['customer_phone'])

    # Vehicle details collected from voice
    op.add_column('job_cards', sa.Column('vehicle_registration_collected', sa.String(20), nullable=True))
    op.add_column('job_cards', sa.Column('vehicle_make_collected', sa.String(50), nullable=True))
    op.add_column('job_cards', sa.Column('vehicle_model_collected', sa.String(50), nullable=True))
    op.add_column('job_cards', sa.Column('vehicle_year_collected', sa.Integer(), nullable=True))
    op.add_column('job_cards', sa.Column('vehicle_mileage_collected', sa.Integer(), nullable=True))

    # Service history context for returning customers
    op.add_column('job_cards', sa.Column(
        'service_history_context',
        postgresql.JSONB(astext_type=sa.Text()),
        nullable=True
    ))

    # Customer journey timestamps
    op.add_column('job_cards', sa.Column('customer_arrived_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_cards', sa.Column('conversation_completed_at', sa.DateTime(timezone=True), nullable=True))


def downgrade() -> None:
    # Drop columns in reverse order
    op.drop_column('job_cards', 'conversation_completed_at')
    op.drop_column('job_cards', 'customer_arrived_at')
    op.drop_column('job_cards', 'service_history_context')
    op.drop_column('job_cards', 'vehicle_mileage_collected')
    op.drop_column('job_cards', 'vehicle_year_collected')
    op.drop_column('job_cards', 'vehicle_model_collected')
    op.drop_column('job_cards', 'vehicle_make_collected')
    op.drop_column('job_cards', 'vehicle_registration_collected')

    op.drop_index('ix_job_cards_customer_phone', table_name='job_cards')
    op.drop_column('job_cards', 'customer_type_collected')
    op.drop_column('job_cards', 'customer_phone')
    op.drop_column('job_cards', 'customer_name')
