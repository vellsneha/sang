"""Customer pickup orders."""

from alembic import op

from app.db.models_core import Order, OrderLine

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Order.__table__.create(bind)
    OrderLine.__table__.create(bind)


def downgrade() -> None:
    bind = op.get_bind()
    OrderLine.__table__.drop(bind)
    Order.__table__.drop(bind)
