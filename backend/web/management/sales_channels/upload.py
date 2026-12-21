from app.core.uploads import KIND_PHOTO, UploadRule
from web.management.sales_channels import messages

RULE = UploadRule(
    kinds=frozenset({KIND_PHOTO}),
    unreadable_note=messages.LOGO_UNREADABLE_NOTE,
    not_saved=messages.LOGO_NOT_SAVED,
)
