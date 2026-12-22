from datetime import timedelta

PERMISSION_MANAGE = "kehadiran.kelola"

DEFAULT_PAGE_SIZE = 20
MAX_PAGE_SIZE = 100
DAYS_IN_WEEK = 7
MAX_NOTE_LENGTH = 300
NOT_FOUND = 404
# Absen yang diterima server lebih lama dari ini sesudah diambil di perangkat ditandai dikirim terlambat.
LATE_SUBMISSION_AFTER = timedelta(minutes=2)
