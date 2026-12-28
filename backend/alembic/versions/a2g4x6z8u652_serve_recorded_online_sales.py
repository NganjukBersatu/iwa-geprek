"""mark recorded online sales as served

Revision ID: a2g4x6z8u652
Revises: y0e2v4x6r438
Create Date: 2026-12-29 01:00:00.000000

Online sales were saved without a serving time and have no station task, so no screen could ever finish them.
Data only and safe to repeat; down does nothing, because the previous empty value was the fault.
"""
from typing import Sequence, Union

from alembic import op

revision: str = 'a2g4x6z8u652'
down_revision: Union[str, Sequence[str], None] = 'y0e2v4x6r438'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Tahap akhir mengikuti aturan cabang di app/core/orders/stages.py; tanpa daftar sendiri dipakai 'selesai'.
STATEMENTS = (
    "SET LOCAL lock_timeout = '1s'",
    "SET LOCAL statement_timeout = '180s'",
    """
    UPDATE orders AS o SET
        served_at = o.created_at,
        serving_status = COALESCE(
            (
                SELECT CASE
                    WHEN jsonb_typeof(s.order_stages::jsonb) = 'array' AND s.order_stages::jsonb <> '[]'::jsonb THEN COALESCE(
                        (
                            SELECT t.stage ->> 'kode'
                            FROM jsonb_array_elements(s.order_stages::jsonb) WITH ORDINALITY AS t(stage, position)
                            WHERE (t.stage ->> 'akhir')::boolean
                            ORDER BY t.position
                            LIMIT 1
                        ),
                        o.serving_status
                    )
                END
                FROM cafe_settings AS s
                WHERE s.outlet_id = o.outlet_id
            ),
            'selesai'
        )
    WHERE o.sales_channel_id IS NOT NULL
        AND o.served_at IS NULL
        AND o.voided_at IS NULL
        AND NOT EXISTS (SELECT 1 FROM station_tasks AS task WHERE task.order_id = o.id)
    """,
)


def upgrade() -> None:
    for statement in STATEMENTS:
        op.execute(statement)


def downgrade() -> None:
    pass
