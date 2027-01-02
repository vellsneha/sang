"""Keep the MRP of each ordered item, so the bill can show what was saved."""

from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("ALTER TABLE core.order_lines ADD COLUMN IF NOT EXISTS mrp numeric(12,2)")


def downgrade() -> None:
    op.execute("ALTER TABLE core.order_lines DROP COLUMN mrp")
