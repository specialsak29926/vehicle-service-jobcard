"""add_new_user_roles

Revision ID: 60a9ad4a765c
Revises: f6g7h8i9j0k1
Create Date: 2026-01-29 10:27:46.052034+00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '60a9ad4a765c'
down_revision: Union[str, None] = 'f6g7h8i9j0k1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Add new values to the userrole enum type in PostgreSQL
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'dealer'")
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'technician'")
    op.execute("ALTER TYPE userrole ADD VALUE IF NOT EXISTS 'customer'")


def downgrade() -> None:
    # Note: PostgreSQL doesn't support removing enum values easily
    # Would need to create a new enum type and migrate data
    pass
