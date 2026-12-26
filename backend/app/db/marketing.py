"""Connection with no rights on the internal schema."""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import database_url

engine = create_engine(database_url("MARKETING"), pool_pre_ping=True,
                       connect_args={"options": "-c timezone=Asia/Kolkata"})
Session = sessionmaker(engine, expire_on_commit=False)


def session():
    with Session() as db:
        yield db
