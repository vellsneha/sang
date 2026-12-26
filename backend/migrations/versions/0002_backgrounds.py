"""AI backgrounds and the record of what was sent out."""

from alembic import op

from app.db.models_marketing import Background, OutboundRequest

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Background.__table__.create(bind)
    OutboundRequest.__table__.create(bind)
    op.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON marketing.backgrounds TO sang_marketing")
    op.execute("GRANT SELECT, INSERT ON marketing.outbound_requests TO sang_marketing")
    op.execute("GRANT USAGE ON ALL SEQUENCES IN SCHEMA marketing TO sang_marketing")


def downgrade() -> None:
    bind = op.get_bind()
    OutboundRequest.__table__.drop(bind)
    Background.__table__.drop(bind)
