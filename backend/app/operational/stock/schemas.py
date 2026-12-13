from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field

from app.operational.stock.constants import MAX_NOTE_LENGTH

QUANTITY = Field(gt=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="In the unit of the ingredient")


class TabletStockIngredientOut(BaseModel):
    id: str
    name: str
    unit: str | None
    category: str | None
    stock: Decimal
    minimum: Decimal
    opening: Decimal | None = Field(description="Stok awal periode berjalan; kosong berarti belum diisi")
    package_size: Decimal = Field(description="Isi satu kemasan beli dalam satuan bahan; 1 atau kurang berarti tanpa kemasan")
    is_indirect: bool = Field(description="Berkurang lewat catatan keluar manual, bukan lewat resep")


class TabletStockIngredientPageOut(BaseModel):
    items: list[TabletStockIngredientOut]
    total: int
    page: int
    size: int


class TabletStockCauseOut(BaseModel):
    code: str
    label: str


class TabletStockReceiptIn(BaseModel):
    ingredient_id: str = Field(min_length=1)
    qty: Decimal = QUANTITY
    note: str | None = Field(None, max_length=MAX_NOTE_LENGTH)


class TabletStockWasteIn(TabletStockReceiptIn):
    cause: str = Field(min_length=1)


class TabletStockUseIn(BaseModel):
    ingredient_id: str = Field(min_length=1)
    qty: Decimal = QUANTITY
    cause: str = Field(min_length=1, max_length=30)
    note: str | None = Field(None, max_length=MAX_NOTE_LENGTH)
    client_id: str = Field(min_length=8, max_length=64, description="Kunci acak dari tablet; kirim ulang dengan kunci sama mengembalikan catatan pertama")


class TabletStockDailyUseIn(BaseModel):
    """Hitungan hari ini untuk bahan tidak langsung; jumlah terpakai dihitung server."""

    ingredient_id: str = Field(min_length=1)
    opened: Decimal = Field(ge=0, max_digits=16, decimal_places=3)
    remaining: Decimal = Field(ge=0, max_digits=16, decimal_places=3)
    previous: Decimal | None = Field(None, ge=0, max_digits=16, decimal_places=3, description="Hanya dibaca bila belum ada isian sebelumnya")
    note: str | None = Field(None, max_length=MAX_NOTE_LENGTH)


class TabletStockDailyUseStateOut(BaseModel):
    previous: Decimal | None = Field(description="Sisa pada isian terakhir sebelum hari ini; kosong bila belum pernah")
    opened: Decimal | None = Field(description="Isian hari ini bila sudah ada")
    remaining: Decimal | None
    note: str | None


class TabletStockTrialIn(BaseModel):
    ingredient_id: str = Field(min_length=1)
    qty: Decimal = QUANTITY
    note: str = Field(min_length=1, max_length=MAX_NOTE_LENGTH)


class TabletStockMovementUpdateIn(BaseModel):
    """A field left out stays as it was; the direction of a movement never flips."""

    qty: Decimal | None = Field(None, gt=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="The size; its sign follows the kind of the movement")
    note: str | None = Field(None, max_length=MAX_NOTE_LENGTH)


class TabletStockMovementOut(BaseModel):
    id: str
    ingredient_id: str | None
    ingredient_name: str
    unit: str | None
    qty: Decimal
    kind: str
    cause_label: str | None
    note: str | None
    user_name: str | None
    created_at: datetime
    opened_qty: Decimal | None = Field(None, description="Hanya pada isian pemakaian harian")
    remaining_qty: Decimal | None = None
    total_price: Decimal | None = Field(None, description="Nilai rupiah catatan keluar")
    price_estimated: bool = False
    proof_url: str | None = Field(None, description="Foto nota atau bukti; kosong bila belum dilampirkan")
    from_sale: bool = Field(description="Written by a sale; it cannot be corrected or removed")
    from_count: bool = Field(description="Written by closing a count; it can be corrected but not removed")
    from_opening: bool = Field(description="Stok awal periode; diubah atau dihapus lewat kartu stok awal, bukan dari riwayat")


class TabletStockMovementPageOut(BaseModel):
    items: list[TabletStockMovementOut]
    total: int
    page: int
    size: int


class TabletStockRequestOut(BaseModel):
    status: str = Field(description="pending, rejected, atau closed")
    note: str | None
    requested_by: str | None
    created_at: datetime
    decided_by: str | None
    decided_at: datetime | None


class TabletStockOpeningPeriodOut(BaseModel):
    start: date
    close_start: date = Field(description="Awal rentang yang ditutup berikutnya, sama dengan web (periode cabang)")
    close_end: date = Field(description="Akhir rentang yang ditutup berikutnya; hari ini bila periode berjalan belum selesai")
    filled: int = Field(description="Bahan aktif yang stok awal periodenya sudah diisi")
    total: int = Field(description="Bahan aktif cabang")
    request: TabletStockRequestOut | None = Field(description="Pengajuan tutup periode terakhir untuk periode ini")


class TabletStockJourneyOut(BaseModel):
    start: date
    opening: Decimal
    opening_set: bool
    opening_by: str | None
    opening_at: datetime | None
    received: Decimal
    sold: Decimal
    wasted: Decimal
    trial: Decimal
    adjusted: Decimal
    stock: Decimal


class TabletStockOpeningIn(BaseModel):
    qty: Decimal = Field(ge=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="Stok awal dalam satuan bahan")


class TabletStockOpeningRowIn(BaseModel):
    """One row of filling many openings at once from the tablet; the branch and period come from the tablet, never from the row."""

    ingredient_id: str = Field(min_length=1, max_length=64)
    qty: Decimal = Field(ge=0, le=Decimal("999999999"), max_digits=12, decimal_places=3, description="Stok awal dalam satuan bahan")


class TabletStockCloseRequestIn(BaseModel):
    note: str | None = Field(None, max_length=MAX_NOTE_LENGTH)


class TabletStockRecipeUseOut(BaseModel):
    menu_item_id: str
    menu_name: str
    qty: Decimal = Field(description="Takaran per porsi dalam satuan bahan")


class TabletStockRecipeUsePageOut(BaseModel):
    items: list[TabletStockRecipeUseOut]
    total: int
    page: int
    size: int