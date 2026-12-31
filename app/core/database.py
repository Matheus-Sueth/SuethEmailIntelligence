from collections.abc import Generator

from sqlalchemy import Engine, create_engine
from sqlmodel import Session

from app.config import get_settings


def build_engine() -> Engine:
    return create_engine(get_settings().database_url, pool_pre_ping=True, pool_recycle=1800)


engine = build_engine()


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
