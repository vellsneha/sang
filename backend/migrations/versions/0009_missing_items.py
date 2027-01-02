"""The store can say an item is not available; the customer then removes or replaces it."""

from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE core.order_lines ADD COLUMN IF NOT EXISTS missing boolean NOT NULL DEFAULT false")


def downgrade() -> None:
    op.execute("ALTER TABLE core.order_lines DROP COLUMN missing")
