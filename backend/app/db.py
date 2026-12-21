"""Database connection. SQLite in development; change DATABASE_URL to use Postgres later."""
from collections.abc import Iterator

from sqlalchemy import inspect, text
from sqlmodel import Session, SQLModel, create_engine

from app.config import settings

# check_same_thread=False lets FastAPI use the SQLite connection from different threads.
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)


def create_db_and_tables() -> None:
    import app.models  # noqa: F401  (registers the tables with SQLModel)

    SQLModel.metadata.create_all(engine)
    add_missing_columns()


def add_missing_columns() -> None:
    """create_all() makes new tables but never changes existing ones. When a later phase adds a
    column to a table, add it here so everyone's existing database keeps working without a reset.
    (A real project would use a migration tool such as Alembic for this.)"""
    inspector = inspect(engine)
    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if not inspector.has_table(table.name):
                continue
            existing = {c["name"] for c in inspector.get_columns(table.name)}
            for column in table.columns:
                if column.name not in existing and column.nullable:
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{column.name}" {column.type.compile(engine.dialect)}'))


def get_session() -> Iterator[Session]:
    """FastAPI dependency: gives each request its own database session."""
    with Session(engine) as session:
        yield session
