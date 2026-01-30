"""Add conversation_sessions table for AI intake flow

Revision ID: f7a8b9c0d1e2
Revises: d9h3f5g4c123
Create Date: 2026-01-28 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "f7a8b9c0d1e2"
down_revision: Union[str, None] = "d9h3f5g4c123"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create conversation_sessions table (using VARCHAR for state columns for flexibility)
    op.create_table(
        'conversation_sessions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('tenant_id', sa.UUID(), nullable=False),
        sa.Column('customer_id', sa.UUID(), nullable=True),
        sa.Column('vehicle_id', sa.UUID(), nullable=True),
        sa.Column('state', sa.String(50), nullable=False, server_default='welcome'),
        sa.Column('customer_type', sa.String(20), nullable=False, server_default='unknown'),
        sa.Column('collected_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('audio_segments', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='[]'),
        sa.Column('prompt_audio_cache', postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default='{}'),
        sa.Column('service_history_context', postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('last_activity_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resulting_job_card_id', sa.UUID(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('device_type', sa.String(50), nullable=True),
        sa.Column('channel', sa.String(50), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False, server_default=sa.text('NOW()')),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['tenant_id'], ['tenants.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['customer_id'], ['users.id']),
        sa.ForeignKeyConstraint(['vehicle_id'], ['vehicles.id']),
        sa.ForeignKeyConstraint(['resulting_job_card_id'], ['job_cards.id']),
    )

    # Create indexes
    op.create_index('ix_conversation_sessions_tenant_id', 'conversation_sessions', ['tenant_id'])
    op.create_index('ix_conversation_sessions_customer_id', 'conversation_sessions', ['customer_id'])
    op.create_index('ix_conversation_sessions_state', 'conversation_sessions', ['state'])
    op.create_index(
        'ix_conversation_sessions_active',
        'conversation_sessions',
        ['tenant_id', 'state'],
        postgresql_where=sa.text("state NOT IN ('complete', 'cancelled', 'timed_out', 'error')")
    )


def downgrade() -> None:
    # Drop indexes
    op.drop_index('ix_conversation_sessions_active', table_name='conversation_sessions')
    op.drop_index('ix_conversation_sessions_state', table_name='conversation_sessions')
    op.drop_index('ix_conversation_sessions_customer_id', table_name='conversation_sessions')
    op.drop_index('ix_conversation_sessions_tenant_id', table_name='conversation_sessions')

    # Drop table
    op.drop_table('conversation_sessions')
