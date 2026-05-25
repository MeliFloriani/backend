from sqlalchemy.schema import CreateColumn
from sqlmodel import SQLModel, create_engine, text

from .config import settings

# Import models so SQLModel.metadata is populated before creating/syncing tables.
import app.models  # noqa: F401

# Create engine
engine = create_engine(
    settings.database_url,
    echo=False,
    pool_pre_ping=True,
)


def create_db_and_tables() -> None:
    """Create tables and add safe missing nullable columns.

    SQLModel.metadata.create_all() creates missing tables, but it does not alter
    existing tables. During local development this project evolves without
    Alembic migrations, so additive nullable fields such as `deleted_at` must be
    synced explicitly to avoid runtime UndefinedColumn errors.
    """
    SQLModel.metadata.create_all(engine)
    _add_missing_nullable_columns()


def _add_missing_nullable_columns() -> None:
    """Add nullable/model-default columns that are missing in existing tables."""
    if engine.dialect.name != "postgresql":
        return

    with engine.begin() as conn:
        result = conn.execute(text("""
            SELECT table_name, column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
        """))
        existing_columns = {}
        for table_name, column_name in result.fetchall():
            existing_columns.setdefault(table_name, set()).add(column_name)

        dialect = conn.dialect
        preparer = dialect.identifier_preparer

        for table in SQLModel.metadata.sorted_tables:
            table_existing_columns = existing_columns.get(table.name)
            if table_existing_columns is None:
                continue

            for column in table.columns:
                if column.name in table_existing_columns:
                    continue
                if (
                    column.primary_key
                    or (
                        not column.nullable
                        and column.default is None
                        and column.server_default is None
                    )
                ):
                    continue

                column_definition = str(CreateColumn(column).compile(dialect=dialect))
                conn.execute(
                    text(
                        f"ALTER TABLE {preparer.quote(table.name)} "
                        f"ADD COLUMN {column_definition}"
                    )
                )
