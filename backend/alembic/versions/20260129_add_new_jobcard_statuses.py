"""Add new job card statuses for 3-tier workflow

Revision ID: f6g7h8i9j0k1
Revises: e5f6g7h8i9j0
Create Date: 2026-01-29 12:00:00.000000

Adds new status values to the jobcardstatus enum for the 3-tier job card system.
"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f6g7h8i9j0k1"
down_revision: Union[str, None] = "e5f6g7h8i9j0"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create job_card_level enum if it doesn't exist
    # SQLAlchemy sends enum NAME (uppercase) by default
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'job_card_level') THEN
                CREATE TYPE job_card_level AS ENUM ('CUSTOMER', 'DEALER', 'TECHNICIAN');
            END IF;
        END$$;
    """)

    # Add new status values to the jobcardstatus enum
    # PostgreSQL requires ALTER TYPE to add new enum values

    # New 3-tier workflow statuses
    # SQLAlchemy sends enum NAME (uppercase) by default, not value
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'CUSTOMER_SUBMITTED'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'READY_FOR_AI'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'AI_PROCESSING'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'DEALER_REVIEW'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'READY_FOR_INSPECTION'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'INSPECTION_IN_PROGRESS'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'QUOTE_READY'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'AWAITING_APPROVAL'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'PARTIALLY_APPROVED'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'WORK_IN_PROGRESS'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'COMPLETED'")
    op.execute("ALTER TYPE jobcardstatus ADD VALUE IF NOT EXISTS 'CANCELLED'")


def downgrade() -> None:
    # Note: PostgreSQL doesn't support removing enum values easily
    # Would need to recreate the enum type, which is complex
    # For now, we'll leave the values in place
    pass
