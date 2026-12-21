"""Database reads for the sales source screen; every read is one query, however many branches it covers."""
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.category import Category
from app.models.menu_item import MenuItem
from app.models.sales_channel import SalesChannel, SalesChannelPrice


def find(db: Session, channel_id: str) -> SalesChannel | None:
    return db.get(SalesChannel, channel_id)


def of_branches(db: Session, outlet_ids: list[str]) -> list[SalesChannel]:
    if not outlet_ids:
        return []
    return list(
        db.scalars(
            select(SalesChannel)
            .where(SalesChannel.outlet_id.in_(outlet_ids))
            .order_by(SalesChannel.outlet_id, SalesChannel.position, SalesChannel.label, SalesChannel.id)
        ).all()
    )


def label_owner(db: Session, outlet_id: str, label: str) -> SalesChannel | None:
    """The source of this branch already named so, whatever the letter case; the unique index uses the same lower()."""
    return db.scalar(select(SalesChannel).where(SalesChannel.outlet_id == outlet_id, func.lower(SalesChannel.label) == label.lower()))


def count_in(db: Session, outlet_id: str) -> int:
    return db.scalar(select(func.count(SalesChannel.id)).where(SalesChannel.outlet_id == outlet_id)) or 0


def in_branches(db: Session, outlet_ids: list[str]) -> list[SalesChannel]:
    """Every source of these branches, to find twins, name clashes, and the next position without one query per branch."""
    return list(db.scalars(select(SalesChannel).where(SalesChannel.outlet_id.in_(outlet_ids))).all())


def all_menus(db: Session) -> list[MenuItem]:
    # shortcut: seluruh katalog dimuat sekali lalu disaring per cabang di Python karena outlet_ids berupa JSON tanpa indeks, naikkan ke query jsonb bila katalog melewati beberapa ribu menu.
    return list(db.scalars(select(MenuItem).order_by(MenuItem.name, MenuItem.id)).all())


def sold_at(menus: list[MenuItem], outlet_id: str) -> list[MenuItem]:
    """Menus sold at the branch: those open to every branch and those listing it."""
    return [menu for menu in menus if not menu.outlet_ids or outlet_id in menu.outlet_ids]


def category_names(db: Session, category_ids: set[str]) -> dict[str, str]:
    if not category_ids:
        return {}
    return dict(db.execute(select(Category.id, Category.name).where(Category.id.in_(category_ids))).tuples().all())


def twins_of(db: Session, master_id: str, outlet_id: str) -> list[SalesChannel]:
    """The same source at the other branches, found by its master id."""
    return list(db.scalars(select(SalesChannel).where(SalesChannel.master_id == master_id, SalesChannel.outlet_id != outlet_id)).all())


def custom_rows(db: Session, channel_ids: list[str]) -> list[SalesChannelPrice]:
    if not channel_ids:
        return []
    return list(db.scalars(select(SalesChannelPrice).where(SalesChannelPrice.sales_channel_id.in_(channel_ids))).all())
