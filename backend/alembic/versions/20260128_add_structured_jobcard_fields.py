"""Add structured job card fields for 3-tier system

Revision ID: c3d4e5f6g7h8
Revises: b2c3d4e5f6g7
Create Date: 2026-01-28 15:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "c3d4e5f6g7h8"
down_revision: Union[str, None] = "b2c3d4e5f6g7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum for job card level
    job_card_level = postgresql.ENUM(
        'customer', 'dealer', 'technician',
        name='job_card_level',
        create_type=False
    )
    job_card_level.create(op.get_bind(), checkfirst=True)

    # Add new status values to job_card_status enum
    # Note: PostgreSQL enums can't be modified easily, so we use VARCHAR for status flexibility
    # The status column already exists as an enum, but we'll handle new values in code

    # =========================================================================
    # 3-TIER STRUCTURED JOB CARD FIELDS
    # =========================================================================

    # Job Card Level
    op.add_column('job_cards', sa.Column('level', sa.Enum('customer', 'dealer', 'technician', name='job_card_level'), nullable=True))

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOMER LEVEL DATA
    # ─────────────────────────────────────────────────────────────────────────
    op.add_column('job_cards', sa.Column('conversation_session_id', sa.UUID(), nullable=True))
    op.add_column('job_cards', sa.Column('raw_customer_complaint', sa.Text(), nullable=True))
    op.add_column('job_cards', sa.Column('customer_feedback', sa.Text(), nullable=True))

    # Create index and foreign key for conversation_session_id
    op.create_index('ix_job_cards_conversation_session_id', 'job_cards', ['conversation_session_id'])
    op.create_foreign_key(
        'fk_job_cards_conversation_session_id',
        'job_cards', 'conversation_sessions',
        ['conversation_session_id'], ['id']
    )

    # ─────────────────────────────────────────────────────────────────────────
    # DEALER LEVEL DATA (Structured Selections)
    # ─────────────────────────────────────────────────────────────────────────
    op.add_column('job_cards', sa.Column('structured_service_type', sa.String(50), nullable=True))
    op.add_column('job_cards', sa.Column('service_type_ai_suggested', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('job_cards', sa.Column('service_type_ai_confidence', sa.Float(), nullable=True))

    op.add_column('job_cards', sa.Column('maintenance_selections', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('job_cards', sa.Column('other_maintenance_specify', sa.String(500), nullable=True))

    op.add_column('job_cards', sa.Column('repair_selections', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('job_cards', sa.Column('other_repair_specify', sa.String(500), nullable=True))

    op.add_column('job_cards', sa.Column('ai_selections_metadata', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    op.add_column('job_cards', sa.Column('brand_checklist_id', sa.String(50), nullable=True))
    op.add_column('job_cards', sa.Column('checklist_selections', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # Create foreign key for brand_checklist_id
    op.create_foreign_key(
        'fk_job_cards_brand_checklist_id',
        'job_cards', 'brand_checklists',
        ['brand_checklist_id'], ['id']
    )

    op.add_column('job_cards', sa.Column('dealer_confirmed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_cards', sa.Column('dealer_confirmed_by_id', sa.UUID(), nullable=True))
    op.create_foreign_key(
        'fk_job_cards_dealer_confirmed_by_id',
        'job_cards', 'users',
        ['dealer_confirmed_by_id'], ['id']
    )

    # ─────────────────────────────────────────────────────────────────────────
    # TECHNICIAN LEVEL DATA (Inspection Results)
    # ─────────────────────────────────────────────────────────────────────────
    op.add_column('job_cards', sa.Column('assigned_technician_id', sa.UUID(), nullable=True))
    op.create_index('ix_job_cards_assigned_technician_id', 'job_cards', ['assigned_technician_id'])
    op.create_foreign_key(
        'fk_job_cards_assigned_technician_id',
        'job_cards', 'users',
        ['assigned_technician_id'], ['id']
    )

    op.add_column('job_cards', sa.Column('inspection_started_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_cards', sa.Column('inspection_completed_at', sa.DateTime(timezone=True), nullable=True))

    op.add_column('job_cards', sa.Column('inspection_findings', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('job_cards', sa.Column('additional_findings', postgresql.JSONB(astext_type=sa.Text()), nullable=True))

    # Quote Summary
    op.add_column('job_cards', sa.Column('parts_total', sa.Numeric(12, 2), nullable=True))
    op.add_column('job_cards', sa.Column('labor_total', sa.Numeric(12, 2), nullable=True))
    op.add_column('job_cards', sa.Column('tax_amount', sa.Numeric(12, 2), nullable=True))
    op.add_column('job_cards', sa.Column('quote_grand_total', sa.Numeric(12, 2), nullable=True))
    op.add_column('job_cards', sa.Column('quote_generated_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_cards', sa.Column('quote_sent_at', sa.DateTime(timezone=True), nullable=True))

    # ─────────────────────────────────────────────────────────────────────────
    # CUSTOMER APPROVAL DATA
    # ─────────────────────────────────────────────────────────────────────────
    op.add_column('job_cards', sa.Column('approved_findings', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('job_cards', sa.Column('declined_findings', postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.add_column('job_cards', sa.Column('approved_total', sa.Numeric(12, 2), nullable=True))
    op.add_column('job_cards', sa.Column('customer_approval_date', sa.DateTime(timezone=True), nullable=True))
    op.add_column('job_cards', sa.Column('customer_signature', sa.Text(), nullable=True))

    # Create index for level to efficiently query by job card tier
    op.create_index('ix_job_cards_level', 'job_cards', ['level'])

    # Create composite index for tenant + level queries
    op.create_index('ix_job_cards_tenant_level', 'job_cards', ['tenant_id', 'level'])


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_job_cards_tenant_level', table_name='job_cards')
    op.drop_index('ix_job_cards_level', table_name='job_cards')
    op.drop_index('ix_job_cards_assigned_technician_id', table_name='job_cards')
    op.drop_index('ix_job_cards_conversation_session_id', table_name='job_cards')

    # Drop foreign keys
    op.drop_constraint('fk_job_cards_assigned_technician_id', 'job_cards', type_='foreignkey')
    op.drop_constraint('fk_job_cards_dealer_confirmed_by_id', 'job_cards', type_='foreignkey')
    op.drop_constraint('fk_job_cards_brand_checklist_id', 'job_cards', type_='foreignkey')
    op.drop_constraint('fk_job_cards_conversation_session_id', 'job_cards', type_='foreignkey')

    # Drop columns - Customer Approval
    op.drop_column('job_cards', 'customer_signature')
    op.drop_column('job_cards', 'customer_approval_date')
    op.drop_column('job_cards', 'approved_total')
    op.drop_column('job_cards', 'declined_findings')
    op.drop_column('job_cards', 'approved_findings')

    # Drop columns - Quote
    op.drop_column('job_cards', 'quote_sent_at')
    op.drop_column('job_cards', 'quote_generated_at')
    op.drop_column('job_cards', 'quote_grand_total')
    op.drop_column('job_cards', 'tax_amount')
    op.drop_column('job_cards', 'labor_total')
    op.drop_column('job_cards', 'parts_total')

    # Drop columns - Technician Level
    op.drop_column('job_cards', 'additional_findings')
    op.drop_column('job_cards', 'inspection_findings')
    op.drop_column('job_cards', 'inspection_completed_at')
    op.drop_column('job_cards', 'inspection_started_at')
    op.drop_column('job_cards', 'assigned_technician_id')

    # Drop columns - Dealer Level
    op.drop_column('job_cards', 'dealer_confirmed_by_id')
    op.drop_column('job_cards', 'dealer_confirmed_at')
    op.drop_column('job_cards', 'checklist_selections')
    op.drop_column('job_cards', 'brand_checklist_id')
    op.drop_column('job_cards', 'ai_selections_metadata')
    op.drop_column('job_cards', 'other_repair_specify')
    op.drop_column('job_cards', 'repair_selections')
    op.drop_column('job_cards', 'other_maintenance_specify')
    op.drop_column('job_cards', 'maintenance_selections')
    op.drop_column('job_cards', 'service_type_ai_confidence')
    op.drop_column('job_cards', 'service_type_ai_suggested')
    op.drop_column('job_cards', 'structured_service_type')

    # Drop columns - Customer Level
    op.drop_column('job_cards', 'customer_feedback')
    op.drop_column('job_cards', 'raw_customer_complaint')
    op.drop_column('job_cards', 'conversation_session_id')

    # Drop columns - Level
    op.drop_column('job_cards', 'level')

    # Drop enum
    sa.Enum(name='job_card_level').drop(op.get_bind(), checkfirst=True)
