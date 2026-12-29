"""Complaints and suggestions from customers."""

from alembic import op

from app.db.models_core import Feedback

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    Feedback.__table__.create(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    Feedback.__table__.drop(op.get_bind())
