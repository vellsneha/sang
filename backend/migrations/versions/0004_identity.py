"""Customer identities, and each store's own name on its offers."""

from alembic import op

from app.db.models_core import Customer

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Customer.__table__.create(op.get_bind())
    op.execute("ALTER TABLE core.orders ADD COLUMN IF NOT EXISTS customer_id integer")
    op.execute("CREATE INDEX IF NOT EXISTS ix_orders_customer_id ON core.orders (customer_id)")
    op.execute("INSERT INTO core.customers (store_id, contact, name, language) "
               "SELECT DISTINCT ON (store_id, customer) store_id, customer, customer_name, 'en' "
               "FROM core.orders ORDER BY store_id, customer, id DESC")
    op.execute("UPDATE core.orders o SET customer_id = c.id FROM core.customers c "
               "WHERE c.store_id = o.store_id AND c.contact = o.customer")
    op.execute("ALTER TABLE marketing.publishable_offers ADD COLUMN store_name varchar NOT NULL DEFAULT ''")
    op.execute("UPDATE marketing.publishable_offers o SET store_name = s.name FROM core.stores s "
               "WHERE s.id = o.store_id")


def downgrade() -> None:
    op.execute("ALTER TABLE marketing.publishable_offers DROP COLUMN store_name")
    op.execute("ALTER TABLE core.orders DROP COLUMN customer_id")
    Customer.__table__.drop(op.get_bind())
