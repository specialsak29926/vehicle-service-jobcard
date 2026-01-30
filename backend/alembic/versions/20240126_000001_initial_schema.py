"""Initial schema

Revision ID: 20240126_000001
Revises:
Create Date: 2024-01-26 00:00:01

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '20240126_000001'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create enum types
    op.execute("CREATE TYPE user_role AS ENUM ('admin', 'advisor', 'viewer')")
    op.execute("CREATE TYPE job_card_status AS ENUM ('uploading', 'processing', 'review', 'approved', 'reopened', 'rejected')")

    # Create tenants table
    op.create_table(
        'tenants',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('address', sa.Text, nullable=True),
        sa.Column('phone', sa.String(20), nullable=True),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Create users table
    op.create_table(
        'users',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('phone', sa.String(15), unique=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=True),
        sa.Column('email', sa.String(255), nullable=True),
        sa.Column('role', postgresql.ENUM('admin', 'advisor', 'viewer', name='user_role', create_type=False), nullable=False, default='advisor'),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('profile_photo_url', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_users_tenant', 'users', ['tenant_id'])
    op.create_index('idx_users_phone', 'users', ['phone'])

    # Create vehicles table
    op.create_table(
        'vehicles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('registration_no', sa.String(20), nullable=False),
        sa.Column('make', sa.String(100), nullable=False),
        sa.Column('model', sa.String(100), nullable=False),
        sa.Column('variant', sa.String(100), nullable=True),
        sa.Column('year', sa.Integer, nullable=True),
        sa.Column('color', sa.String(50), nullable=True),
        sa.Column('vin', sa.String(50), nullable=True),
        sa.Column('engine_no', sa.String(50), nullable=True),
        sa.Column('customer_name', sa.String(255), nullable=False),
        sa.Column('customer_phone', sa.String(15), nullable=False),
        sa.Column('customer_email', sa.String(255), nullable=True),
        sa.Column('customer_address', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.UniqueConstraint('tenant_id', 'registration_no', name='uq_tenant_registration'),
    )
    op.create_index('idx_vehicles_tenant', 'vehicles', ['tenant_id'])
    op.create_index('idx_vehicles_registration', 'vehicles', ['tenant_id', 'registration_no'])
    op.create_index('idx_vehicles_customer_phone', 'vehicles', ['tenant_id', 'customer_phone'])

    # Create issue_categories table
    op.create_table(
        'issue_categories',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(100), unique=True, nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('display_order', sa.Integer, default=0),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )

    # Create standard_issues table
    op.create_table(
        'standard_issues',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('category_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('issue_categories.id', ondelete='CASCADE'), nullable=False),
        sa.Column('code', sa.String(20), unique=True, nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('keywords', postgresql.ARRAY(sa.String), nullable=True),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_standard_issues_category', 'standard_issues', ['category_id'])

    # Create job_cards table
    op.create_table(
        'job_cards',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('tenant_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('vehicle_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('vehicles.id'), nullable=False),
        sa.Column('advisor_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('audio_file_path', sa.String(500), nullable=False),
        sa.Column('audio_duration_seconds', sa.Float, nullable=True),
        sa.Column('transcript', sa.Text, nullable=True),
        sa.Column('status', postgresql.ENUM('uploading', 'processing', 'review', 'approved', 'reopened', 'rejected', name='job_card_status', create_type=False), nullable=False, default='uploading'),
        sa.Column('version', sa.Integer, default=1),
        sa.Column('reopen_count', sa.Integer, default=0),
        sa.Column('reopen_reason', sa.Text, nullable=True),
        sa.Column('reopened_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('reopened_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('approved_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('processing_started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('processing_error', sa.Text, nullable=True),
        sa.Column('manual_entry_required', sa.Boolean, default=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_job_cards_tenant_status', 'job_cards', ['tenant_id', 'status'])
    op.create_index('idx_job_cards_tenant_created', 'job_cards', ['tenant_id', 'created_at'])
    op.create_index('idx_job_cards_vehicle', 'job_cards', ['vehicle_id'])
    op.create_index('idx_job_cards_advisor', 'job_cards', ['advisor_id'])

    # Create job_card_issues table
    op.create_table(
        'job_card_issues',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_card_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('job_cards.id', ondelete='CASCADE'), nullable=False),
        sa.Column('raw_text', sa.Text, nullable=False),
        sa.Column('normalized_text', sa.Text, nullable=True),
        sa.Column('start_time_seconds', sa.Float, nullable=True),
        sa.Column('end_time_seconds', sa.Float, nullable=True),
        sa.Column('standard_issue_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('standard_issues.id'), nullable=True),
        sa.Column('category_name', sa.String(100), nullable=True),
        sa.Column('confidence_score', sa.Float, nullable=True),
        sa.Column('is_other', sa.Boolean, default=False),
        sa.Column('manually_edited', sa.Boolean, default=False),
        sa.Column('edited_text', sa.Text, nullable=True),
        sa.Column('edited_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('edited_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_job_card_issues_job_card', 'job_card_issues', ['job_card_id'])

    # Create job_card_history table
    op.create_table(
        'job_card_history',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('job_card_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('job_cards.id', ondelete='CASCADE'), nullable=False),
        sa.Column('version', sa.Integer, nullable=False),
        sa.Column('issues_snapshot', postgresql.JSONB, nullable=False),
        sa.Column('transcript_snapshot', sa.Text, nullable=True),
        sa.Column('action', sa.String(50), nullable=False),
        sa.Column('action_by_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('action_reason', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    op.create_index('idx_job_card_history_job_card', 'job_card_history', ['job_card_id', 'version'])


def downgrade() -> None:
    op.drop_table('job_card_history')
    op.drop_table('job_card_issues')
    op.drop_table('job_cards')
    op.drop_table('standard_issues')
    op.drop_table('issue_categories')
    op.drop_table('vehicles')
    op.drop_table('users')
    op.drop_table('tenants')
    op.execute("DROP TYPE job_card_status")
    op.execute("DROP TYPE user_role")
