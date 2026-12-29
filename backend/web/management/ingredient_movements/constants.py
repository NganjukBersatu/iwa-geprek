from app.core.auth import AnyOf

PERMISSION_VIEW = "stok.lihat"
PERMISSION_RECEIVE = "stok.masuk"
PERMISSION_ADJUST = "stok.penyesuaian"
PERMISSION_CORRECT = "stok.koreksi"
# A purchase note goes with receiving, waste or trial proof with adjusting.
PROOF_GATE = AnyOf((PERMISSION_RECEIVE, PERMISSION_ADJUST))

MAX_NOTE_LENGTH = 255
MAX_SEARCH_LENGTH = 100
MAX_SUPPLIER_LENGTH = 100
# Batas kolom ingredient_cards.unit_price, numeric(12,2).
PRICE_DIGITS = 12
PRICE_DECIMALS = 2
MAX_SUPPLIER_CHOICES = 500
MAX_SUPPLIER_TOTALS = 100
MAX_PURCHASE_LINES = 20
DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
NOT_FOUND = 404
