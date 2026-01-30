"""Fix inputtype enum case - add uppercase values to match SQLAlchemy enum names

Revision ID: a1b2c3d4e5f6
Revises: 0ac5b444e1b4
Create Date: 2026-01-31 04:00:00.000000+00:00

The initial migration created AUDIO, TEXT (uppercase).
The media migration added image, video, multimodal (lowercase).
SQLAlchemy sends enum names (uppercase) by default.
This adds uppercase versions so both cases work.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '0ac5b444e1b4'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'IMAGE'")
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'VIDEO'")
    op.execute("ALTER TYPE inputtype ADD VALUE IF NOT EXISTS 'MULTIMODAL'")


def downgrade() -> None:
    # PostgreSQL does not support removing values from an enum type
    pass
