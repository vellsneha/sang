from alembic import context
from sqlalchemy import text

from app.db import models_core, models_marketing  # noqa: F401  register tables
from app.db.base import metadata
from app.db.core import engine

with engine.connect() as connection:
    for schema in ("core", "marketing"):
        connection.execute(text(f"CREATE SCHEMA IF NOT EXISTS {schema}"))
    connection.commit()
    context.configure(connection=connection, target_metadata=metadata, include_schemas=True,
                      version_table_schema="core")
    with context.begin_transaction():
        context.run_migrations()
