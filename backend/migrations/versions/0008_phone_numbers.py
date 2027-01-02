"""A customer gives a mobile number with an order, so the store can reach them."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE core.customers ADD COLUMN IF NOT EXISTS phone varchar(10) NOT NULL DEFAULT ''")
    op.execute("ALTER TABLE core.orders ADD COLUMN IF NOT EXISTS customer_phone varchar(10) NOT NULL DEFAULT ''")


def downgrade() -> None:
    op.execute("ALTER TABLE core.orders DROP COLUMN customer_phone")
    op.execute("ALTER TABLE core.customers DROP COLUMN phone")
