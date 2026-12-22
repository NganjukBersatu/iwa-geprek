"""The background round that keeps regular schedules filled ahead; safe with several workers, since each person is locked while filled."""
import logging
import threading

from app.core.clock import now
from app.core.database import SessionLocal
from app.employee.schedule.constants import REGULAR_ROUND_SECONDS
from app.employee.schedule.regular import service

log = logging.getLogger("cafe.regular_shifts")

_stopping = threading.Event()


def _run() -> None:
    while True:
        try:
            with SessionLocal() as db:
                extended = service.top_up(db, now())
            if extended:
                log.info("regular schedules extended for %d people", extended)
        except Exception:
            # Batas proses latar: putaran yang gagal dicatat, lalu dicoba lagi di putaran berikutnya.
            log.exception("regular schedules not extended")
        if _stopping.wait(REGULAR_ROUND_SECONDS):
            return


def start() -> None:
    _stopping.clear()
    threading.Thread(target=_run, name="regular-shifts", daemon=True).start()


def stop() -> None:
    _stopping.set()
