"""Mark the items a customer adds to an order they already sent."""

from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE core.order_lines ADD COLUMN IF NOT EXISTS added boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    op.execute("ALTER TABLE core.order_lines DROP COLUMN added")
