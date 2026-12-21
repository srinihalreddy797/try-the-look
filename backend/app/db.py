"""Database connection. SQLite in development; change DATABASE_URL to use Postgres later."""
from collections.abc import Iterator

from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

# check_same_thread=False lets FastAPI use the SQLite connection from different threads.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    import app.models  # noqa: F401  (registers the tables with SQLModel)

    SQLModel.metadata.create_all(engine)


def get_session() -> Iterator[Session]:
    """FastAPI dependency: gives each request its own database session."""
    with Session(engine) as session:
        yield session
