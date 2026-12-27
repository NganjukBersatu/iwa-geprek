from typing import Literal

from pydantic import BaseModel, Field

from web.management.menu_categories.constants import MAX_NAME_LENGTH


MenuGroup = Literal["food", "drink"]


class MenuCategoryCreateIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    menu_group: MenuGroup | None = None


class MenuCategoryUpdateIn(BaseModel):
    name: str = Field(min_length=1, max_length=MAX_NAME_LENGTH)
    # Tidak dikirim berarti tidak berubah, supaya klien lama tidak menghapus penanda.
    menu_group: MenuGroup | None = None


class MenuCategoryRecordOut(BaseModel):
    id: str
    name: str
    menu_group: str | None
    menu_count: int = Field(description="Menus filed under this category")
    station_name: str | None = Field(description="The station that makes this category by default; empty when none is set")
