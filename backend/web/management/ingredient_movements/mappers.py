from decimal import Decimal

from app.core.http import static_url
from app.models.ingredient import INGREDIENT_OUT, INGREDIENT_WASTE, IngredientCard
from app.core.ingredients.causes import BY_CODE, USAGE_BY_CODE
from web.management.ingredient_movements.schemas import CardChangeOut, MovementOut
from app.models.ingredient import IngredientCardChange
from app.core.ingredients.pricing import card_value


def movement_out(card: IngredientCard, user_name: str | None, unit: str | None, base_url: str, current_price: Decimal | None = None) -> MovementOut:
    # Bahan rusak dan pemakaian manual punya daftar sebab sendiri, dan kode "lainnya" ada di keduanya.
    causes = USAGE_BY_CODE if card.kind == INGREDIENT_OUT else BY_CODE
    cause = causes.get(card.cause) if card.cause else None
    total_price, estimated = card_value(card, current_price)
    return MovementOut(
        id=card.id,
        outlet_id=card.outlet_id,
        business_day=card.business_day,
        ingredient_id=card.ingredient_id,
        ingredient_name=card.ingredient_name,
        kind=card.kind,
        unit=unit or "",
        qty=card.qty,
        cause=card.cause,
        cause_label=cause.label if cause else None,
        human_error=cause.human_error if cause and card.kind == INGREDIENT_WASTE else None,
        proof_url=static_url(base_url, card.proof_path),
        order_id=card.order_id,
        count_id=card.count_id,
        note=card.note,
        supplier_name=card.supplier_name,
        unit_price=card.unit_price,
        total_price=total_price,
        price_estimated=estimated,
        purchase_date=card.purchase_date,
        opened_qty=card.opened_qty,
        remaining_qty=card.remaining_qty,
        user_id=card.user_id,
        user_name=user_name,
        created_at=card.created_at,
    )


def _texts(values: dict | None) -> dict[str, str | None] | None:
    # JSONB memberi angka sebagai float; teks aslinya dipakai supaya 0.1 tidak menjadi 0.10000000000000001.
    if values is None:
        return None
    return {key: None if value is None else str(value) for key, value in values.items()}


def change_out(change: IngredientCardChange, user_name: str | None, unit: str | None) -> CardChangeOut:
    return CardChangeOut(
        id=change.id,
        card_id=change.card_id,
        ingredient_id=change.ingredient_id,
        ingredient_name=change.ingredient_name,
        kind=change.kind,
        action=change.action,
        fields=list(change.fields),
        before=_texts(change.before) or {},
        after=_texts(change.after),
        unit=unit,
        user_name=user_name,
        changed_at=change.changed_at,
    )
