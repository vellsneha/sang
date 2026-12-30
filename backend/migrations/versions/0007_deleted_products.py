"""Let the owner delete a product. The row stays, because past orders and prices point to it."""

from alembic import op

revision = "0007"
down_revision = "0006"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE core.products ADD COLUMN IF NOT EXISTS deleted_at timestamp")


def downgrade() -> None:
    op.execute("ALTER TABLE core.products DROP COLUMN deleted_at")
