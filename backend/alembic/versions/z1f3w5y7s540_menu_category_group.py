"""food or drink group on menu categories

Revision ID: z1f3w5y7s540
Revises: y0e2v4x6r438
Create Date: 2026-12-28 04:00:00.000000

Only a nullable column is added, so the running version keeps working; down does nothing, because dropping it would erase the admin's grouping.
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'z1f3w5y7s540'
down_revision: Union[str, Sequence[str], None] = 'y0e2v4x6r438'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

STATEMENTS = (
    "SET LOCAL lock_timeout = '1s'",
    "SET LOCAL statement_timeout = '180s'",
    "ALTER TABLE categories ADD COLUMN IF NOT EXISTS menu_group text",
    """
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE connamespace = current_schema()::regnamespace AND conname = 'ck_categories_menu_group') THEN
            ALTER TABLE categories ADD CONSTRAINT ck_categories_menu_group CHECK (menu_group IN ('food', 'drink')) NOT VALID;
        END IF;
    END $$;
    """,
    "ALTER TABLE categories VALIDATE CONSTRAINT ck_categories_menu_group",
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    pass
