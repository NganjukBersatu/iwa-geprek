"""Indexes built without locking their table (CREATE INDEX CONCURRENTLY), which cannot run inside the transaction a migration is lent.

A migration lists them in CONCURRENT_INDEXES and calls build() from upgrade(). Who runs the migration decides how they are made:
  * plain `alembic upgrade` (Alembic owns the transaction): concurrently, in an autocommit block;
  * scripts/pra_deploy.py (sets DEFER_KEY): skipped here, then made concurrently by ensure() after the checked commit;
  * any other lender of a connection (the demo schema, empty tables): inside the lent transaction, without CONCURRENTLY.
"""
from collections.abc import Callable, Iterable
from dataclasses import dataclass

from sqlalchemy import Connection, text

# Set in alembic config.attributes by the deploy guard, which builds the indexes itself once the migration is committed.
DEFER_KEY = "defer_concurrent_indexes"

_STATE = text(
    "SELECT index_row.indisvalid FROM pg_class AS index_class "
    "JOIN pg_index AS index_row ON index_row.indexrelid = index_class.oid "
    "WHERE index_class.relname = :name AND index_class.relnamespace = current_schema()::regnamespace"
)


@dataclass(frozen=True)
class ConcurrentIndex:
    name: str
    # Everything after the index name, e.g. "ON ingredient_cards (outlet_id) WHERE outlet_id IS NOT NULL".
    definition: str
    unique: bool = False

    def create_sql(self, concurrently: bool) -> str:
        kind = "UNIQUE INDEX" if self.unique else "INDEX"
        mode = " CONCURRENTLY" if concurrently else ""
        return f"CREATE {kind}{mode} {self.name} {self.definition}"


def _plan(conn: Connection, index: ConcurrentIndex, concurrently: bool) -> list[str]:
    """Nothing for a valid index; an invalid leftover of a failed concurrent build is dropped before it is made again."""
    valid = conn.execute(_STATE, {"name": index.name}).scalar()
    if valid is True:
        return []
    mode = " CONCURRENTLY" if concurrently else ""
    drop = [f"DROP INDEX{mode} IF EXISTS {index.name}"] if valid is False else []
    return [*drop, index.create_sql(concurrently)]


def build(indexes: Iterable[ConcurrentIndex]) -> None:
    """Called from a migration's upgrade()."""
    from alembic import context, op

    attributes = context.config.attributes
    if attributes.get(DEFER_KEY):
        return
    if "connection" in attributes:
        for index in indexes:
            for statement in _plan(op.get_bind(), index, concurrently=False):
                op.execute(statement)
        return
    with op.get_context().autocommit_block():
        for index in indexes:
            for statement in _plan(op.get_bind(), index, concurrently=True):
                op.execute(statement)


def drop(indexes: Iterable[ConcurrentIndex]) -> None:
    """Called from a migration's downgrade(); concurrently only when Alembic owns the transaction."""
    from alembic import context, op

    if "connection" in context.config.attributes:
        for index in indexes:
            op.execute(f"DROP INDEX IF EXISTS {index.name}")
        return
    with op.get_context().autocommit_block():
        for index in indexes:
            op.execute(f"DROP INDEX CONCURRENTLY IF EXISTS {index.name}")


def ensure(conn: Connection, indexes: Iterable[ConcurrentIndex], say: Callable[[str], None]) -> list[str]:
    """Builds every missing or invalid index concurrently on an autocommit connection; returns the names that failed."""
    failed: list[str] = []
    for index in indexes:
        statements = _plan(conn, index, concurrently=True)
        if not statements:
            continue
        say(f"Building index {index.name} concurrently...")
        try:
            for statement in statements:
                conn.execute(text(statement))
        except Exception as error:
            # Satu indeks yang gagal tidak menahan yang lain; deploy berikutnya mencobanya lagi.
            say(f"  FAILED {index.name}: {type(error).__name__}: {str(error).splitlines()[0]}")
            failed.append(index.name)
    return failed
