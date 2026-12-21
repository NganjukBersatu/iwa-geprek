"""Server-sent events for the app: which tables changed, so an open screen reloads only what it shows."""
from functools import partial

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core import live
from app.core.auth import current_user, session_still_running
from app.core.database import get_db
from app.models.user import User

router = APIRouter(prefix="/live", tags=["v2-live"])


@router.get("")
async def stream(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    outlet_id = user.locked_outlet_id
    db.close()
    still_running = partial(session_still_running, request.state.login_session_id)
    return live.stream_response(live.changes(outlet_id, still_running))
