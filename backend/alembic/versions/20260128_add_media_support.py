"""Add media support fields to job_cards table

Revision ID: d9h3f5g4c123
Revises: c8g2e4f3b012
Create Date: 2026-01-28 14:00:00.000000+00:00

This migration adds support for optional image/video attachments:
- media_file_paths: JSONB array of uploaded media files
- visual_analysis: JSONB object containing VLM analysis results
- Extends input_type enum with IMAGE, VIDEO, MULTIMODAL values
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'd9h3f5g4c123'
down_revision: Union[str, None] = 'c8g2e4f3b012'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ==========================================================================
    # Extend input_type enum with new values
    # ==========================================================================
    # PostgreSQL enums need to be modified using ALTER TYPE
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'image'")
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'video'")
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'multimodal'")

    # ==========================================================================
    # Add media-related columns to job_cards table
    # ==========================================================================

    # media_file_paths: Array of uploaded media files
    # Structure: [{"path": "tenant/media/uuid.jpg", "type": "image", "order": 1, "original_filename": "photo.jpg"}, ...]
    op.add_column(
        'job_cards',
        sa.Column(
            'media_file_paths',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment='Array of uploaded media files with path, type, and metadata'
        )
    )

    # visual_analysis: VLM analysis results
    # Structure: {"damage_descriptions": [...], "visible_parts": [...], "severity_indicators": [...], "confidence": 0.85}
    op.add_column(
        'job_cards',
        sa.Column(
            'visual_analysis',
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
            comment='VLM analysis results for uploaded images/videos'
        )
    )


def downgrade() -> None:
    # ==========================================================================
    # Remove media-related columns from job_cards table
    # ==========================================================================
    op.drop_column('job_cards', 'visual_analysis')
    op.drop_column('job_cards', 'media_file_paths')

    # Note: PostgreSQL does not support removing values from an enum type.
    # The enum values (image, video, multimodal) will remain but won't affect
    # existing functionality. To fully remove them, you would need to:
    # 1. Create a new enum type without those values
    # 2. Migrate all data
    # 3. Drop the old enum and rename the new one
    # This is left as a manual operation if truly needed.
