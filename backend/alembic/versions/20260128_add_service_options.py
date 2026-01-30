"""Add service options tables for structured job cards

Revision ID: a1b2c3d4e5f6
Revises: f7a8b9c0d1e2
Create Date: 2026-01-28 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a1b2c3d4e5f6"
down_revision: Union[str, None] = "f7a8b9c0d1e2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create maintenance_options table
    op.create_table(
        'maintenance_options',
        sa.Column('id', sa.String(50), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('name_hindi', sa.String(100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('keywords', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('requires_specify', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_maintenance_options_tenant_id', 'maintenance_options', ['tenant_id'])

    # Create repair_options table
    op.create_table(
        'repair_options',
        sa.Column('id', sa.String(50), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('name_hindi', sa.String(100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('keywords', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('requires_specify', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_repair_options_tenant_id', 'repair_options', ['tenant_id'])

    # Create brand_checklists table
    op.create_table(
        'brand_checklists',
        sa.Column('id', sa.String(50), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('brand', sa.String(50), nullable=False),
        sa.Column('model', sa.String(50), nullable=True),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('is_default', sa.Boolean(), nullable=False, server_default='false'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_brand_checklists_tenant_id', 'brand_checklists', ['tenant_id'])
    op.create_index('ix_brand_checklists_brand', 'brand_checklists', ['brand'])

    # Create brand_checklist_items table
    op.create_table(
        'brand_checklist_items',
        sa.Column('id', sa.String(50), nullable=False),
        sa.Column('checklist_id', sa.String(50), nullable=False),
        sa.Column('category', sa.String(50), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('name_hindi', sa.String(255), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('min_value', sa.String(50), nullable=True),
        sa.Column('max_value', sa.String(50), nullable=True),
        sa.Column('unit', sa.String(20), nullable=True),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['checklist_id'], ['brand_checklists.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_brand_checklist_items_checklist_id', 'brand_checklist_items', ['checklist_id'])
    op.create_index('ix_brand_checklist_items_category', 'brand_checklist_items', ['category'])

    # Create service_type_rules table
    op.create_table(
        'service_type_rules',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=True),
        sa.Column('service_count_min', sa.Integer(), nullable=False),
        sa.Column('service_count_max', sa.Integer(), nullable=True),
        sa.Column('mileage_min', sa.Integer(), nullable=True),
        sa.Column('mileage_max', sa.Integer(), nullable=True),
        sa.Column('suggested_service_type', sa.String(50), nullable=False),
        sa.Column('priority', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default='true'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_service_type_rules_tenant_id', 'service_type_rules', ['tenant_id'])


def downgrade() -> None:
    # Drop indexes and tables in reverse order
    op.drop_index('ix_service_type_rules_tenant_id', table_name='service_type_rules')
    op.drop_table('service_type_rules')

    op.drop_index('ix_brand_checklist_items_category', table_name='brand_checklist_items')
    op.drop_index('ix_brand_checklist_items_checklist_id', table_name='brand_checklist_items')
    op.drop_table('brand_checklist_items')

    op.drop_index('ix_brand_checklists_brand', table_name='brand_checklists')
    op.drop_index('ix_brand_checklists_tenant_id', table_name='brand_checklists')
    op.drop_table('brand_checklists')

    op.drop_index('ix_repair_options_tenant_id', table_name='repair_options')
    op.drop_table('repair_options')

    op.drop_index('ix_maintenance_options_tenant_id', table_name='maintenance_options')
    op.drop_table('maintenance_options')
