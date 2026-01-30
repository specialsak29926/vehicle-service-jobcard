"""Add dealership template tables and columns

Revision ID: b7f1d3e2a901
Revises: a664257caba1
Create Date: 2026-01-28 10:00:00.000000+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'b7f1d3e2a901'
down_revision: Union[str, None] = 'a664257caba1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ==========================================================================
    # Create new enum types
    # ==========================================================================
    op.execute("""
        CREATE TYPE service_type AS ENUM (
            'free_service', 'paid_service', 'maintenance', 'repair'
        )
    """)

    op.execute("""
        CREATE TYPE subcategory_code AS ENUM (
            'TUNE_UP', 'WHEEL_ALIGNMENT', 'BRAKES', 'SUSPENSION',
            'BATTERY', 'ENGINE_REPAIR', 'TRANSMISSION_REPAIR', 'OTHER_REPAIRS'
        )
    """)

    op.execute("""
        CREATE TYPE free_service_eligibility AS ENUM (
            'first_service', 'second_service', 'third_service',
            'warranty_coverage', 'recall_campaign', 'goodwill', 'not_eligible'
        )
    """)

    # ==========================================================================
    # Create service_subcategories table
    # ==========================================================================
    op.create_table(
        'service_subcategories',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('code', postgresql.ENUM('TUNE_UP', 'WHEEL_ALIGNMENT', 'BRAKES', 'SUSPENSION',
                                          'BATTERY', 'ENGINE_REPAIR', 'TRANSMISSION_REPAIR', 'OTHER_REPAIRS',
                                          name='subcategory_code', create_type=False),
                  nullable=False),
        sa.Column('name', sa.String(length=100), nullable=False),
        sa.Column('name_hi', sa.String(length=100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('default_service_type', postgresql.ENUM('free_service', 'paid_service', 'maintenance', 'repair',
                                                          name='service_type', create_type=False),
                  nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('code')
    )

    # ==========================================================================
    # Create subcategory_checklist_items table
    # ==========================================================================
    op.create_table(
        'subcategory_checklist_items',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('subcategory_id', sa.Uuid(), nullable=False),
        sa.Column('item_code', sa.String(length=50), nullable=False),
        sa.Column('item_name', sa.String(length=255), nullable=False),
        sa.Column('item_name_hi', sa.String(length=255), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_mandatory', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('regex_patterns', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('keywords', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('requires_specify', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['subcategory_id'], ['service_subcategories.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_subcategory_checklist_items_subcategory_id', 'subcategory_checklist_items', ['subcategory_id'])

    # ==========================================================================
    # Create vehicle_service_history table
    # ==========================================================================
    op.create_table(
        'vehicle_service_history',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('vehicle_id', sa.Uuid(), nullable=False),
        sa.Column('job_card_id', sa.Uuid(), nullable=True),
        sa.Column('service_number', sa.Integer(), nullable=False),
        sa.Column('service_type', postgresql.ENUM('free_service', 'paid_service', 'maintenance', 'repair',
                                                  name='service_type', create_type=False),
                  nullable=False),
        sa.Column('service_date', sa.Date(), nullable=False),
        sa.Column('mileage_at_service', sa.Integer(), nullable=True),
        sa.Column('is_free_service', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('free_service_reason', postgresql.ENUM('first_service', 'second_service', 'third_service',
                                                         'warranty_coverage', 'recall_campaign', 'goodwill', 'not_eligible',
                                                         name='free_service_eligibility', create_type=False),
                  nullable=True),
        sa.Column('warranty_expiry_date', sa.Date(), nullable=True),
        sa.Column('notes', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['job_card_id'], ['job_cards.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_vehicle_service_history_vehicle_id', 'vehicle_service_history', ['vehicle_id'])
    op.create_index('ix_vehicle_service_history_job_card_id', 'vehicle_service_history', ['job_card_id'])

    # ==========================================================================
    # Create job_card_checklist table
    # ==========================================================================
    op.create_table(
        'job_card_checklist',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('job_card_id', sa.Uuid(), nullable=False),
        sa.Column('subcategory_id', sa.Uuid(), nullable=True),
        sa.Column('checklist_item_id', sa.Uuid(), nullable=True),
        # Matching metadata
        sa.Column('is_checked', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('matched_by', sa.String(length=20), nullable=True),
        sa.Column('match_confidence', sa.Float(), nullable=True),
        sa.Column('matched_text', sa.Text(), nullable=True),
        sa.Column('matched_pattern', sa.String(length=255), nullable=True),
        # Specify fields
        sa.Column('specify_text', sa.Text(), nullable=True),
        sa.Column('is_specify_entry', sa.Boolean(), nullable=False, server_default='false'),
        # Service type override
        sa.Column('service_type_override', postgresql.ENUM('free_service', 'paid_service', 'maintenance', 'repair',
                                                           name='service_type', create_type=False),
                  nullable=True),
        # Status tracking
        sa.Column('status', sa.String(length=20), nullable=False, server_default="'pending'"),
        sa.Column('technician_notes', sa.Text(), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_by_id', sa.Uuid(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['job_card_id'], ['job_cards.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['subcategory_id'], ['service_subcategories.id']),
        sa.ForeignKeyConstraint(['checklist_item_id'], ['subcategory_checklist_items.id']),
        sa.ForeignKeyConstraint(['completed_by_id'], ['users.id']),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index('ix_job_card_checklist_job_card_id', 'job_card_checklist', ['job_card_id'])
    op.create_index('ix_job_card_checklist_subcategory_id', 'job_card_checklist', ['subcategory_id'])

    # ==========================================================================
    # Add new columns to job_cards table
    # ==========================================================================
    op.add_column('job_cards', sa.Column('overall_service_type',
                                         postgresql.ENUM('free_service', 'paid_service', 'maintenance', 'repair',
                                                         name='service_type', create_type=False),
                                         nullable=True))
    op.add_column('job_cards', sa.Column('is_free_service', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('job_cards', sa.Column('free_service_reason',
                                         postgresql.ENUM('first_service', 'second_service', 'third_service',
                                                         'warranty_coverage', 'recall_campaign', 'goodwill', 'not_eligible',
                                                         name='free_service_eligibility', create_type=False),
                                         nullable=True))
    op.add_column('job_cards', sa.Column('service_number', sa.Integer(), nullable=True))
    op.add_column('job_cards', sa.Column('checklist_completed', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('job_cards', sa.Column('checklist_completed_at', sa.DateTime(timezone=True), nullable=True))

    # ==========================================================================
    # Add new columns to job_card_issues table
    # ==========================================================================
    op.add_column('job_card_issues', sa.Column('subcategory_id', sa.Uuid(), nullable=True))
    op.add_column('job_card_issues', sa.Column('checklist_item_id', sa.Uuid(), nullable=True))
    op.add_column('job_card_issues', sa.Column('determined_service_type',
                                               postgresql.ENUM('free_service', 'paid_service', 'maintenance', 'repair',
                                                               name='service_type', create_type=False),
                                               nullable=True))
    op.add_column('job_card_issues', sa.Column('free_service_eligible', sa.Boolean(), nullable=True, server_default='false'))
    op.add_column('job_card_issues', sa.Column('free_service_reason',
                                               postgresql.ENUM('first_service', 'second_service', 'third_service',
                                                               'warranty_coverage', 'recall_campaign', 'goodwill', 'not_eligible',
                                                               name='free_service_eligibility', create_type=False),
                                               nullable=True))
    op.add_column('job_card_issues', sa.Column('regex_match_pattern', sa.String(length=255), nullable=True))
    op.add_column('job_card_issues', sa.Column('match_method', sa.String(length=20), nullable=True))

    # Add foreign key constraints for job_card_issues
    op.create_foreign_key('fk_job_card_issues_subcategory', 'job_card_issues', 'service_subcategories',
                          ['subcategory_id'], ['id'])
    op.create_foreign_key('fk_job_card_issues_checklist_item', 'job_card_issues', 'subcategory_checklist_items',
                          ['checklist_item_id'], ['id'])


def downgrade() -> None:
    # ==========================================================================
    # Remove foreign keys from job_card_issues
    # ==========================================================================
    op.drop_constraint('fk_job_card_issues_checklist_item', 'job_card_issues', type_='foreignkey')
    op.drop_constraint('fk_job_card_issues_subcategory', 'job_card_issues', type_='foreignkey')

    # ==========================================================================
    # Remove columns from job_card_issues
    # ==========================================================================
    op.drop_column('job_card_issues', 'match_method')
    op.drop_column('job_card_issues', 'regex_match_pattern')
    op.drop_column('job_card_issues', 'free_service_reason')
    op.drop_column('job_card_issues', 'free_service_eligible')
    op.drop_column('job_card_issues', 'determined_service_type')
    op.drop_column('job_card_issues', 'checklist_item_id')
    op.drop_column('job_card_issues', 'subcategory_id')

    # ==========================================================================
    # Remove columns from job_cards
    # ==========================================================================
    op.drop_column('job_cards', 'checklist_completed_at')
    op.drop_column('job_cards', 'checklist_completed')
    op.drop_column('job_cards', 'service_number')
    op.drop_column('job_cards', 'free_service_reason')
    op.drop_column('job_cards', 'is_free_service')
    op.drop_column('job_cards', 'overall_service_type')

    # ==========================================================================
    # Drop tables
    # ==========================================================================
    op.drop_index('ix_job_card_checklist_subcategory_id', table_name='job_card_checklist')
    op.drop_index('ix_job_card_checklist_job_card_id', table_name='job_card_checklist')
    op.drop_table('job_card_checklist')

    op.drop_index('ix_vehicle_service_history_job_card_id', table_name='vehicle_service_history')
    op.drop_index('ix_vehicle_service_history_vehicle_id', table_name='vehicle_service_history')
    op.drop_table('vehicle_service_history')

    op.drop_index('ix_subcategory_checklist_items_subcategory_id', table_name='subcategory_checklist_items')
    op.drop_table('subcategory_checklist_items')

    op.drop_table('service_subcategories')

    # ==========================================================================
    # Drop enum types
    # ==========================================================================
    op.execute("DROP TYPE IF EXISTS free_service_eligibility")
    op.execute("DROP TYPE IF EXISTS subcategory_code")
    op.execute("DROP TYPE IF EXISTS service_type")
