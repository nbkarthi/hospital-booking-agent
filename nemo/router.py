"""Nemo router — FastAPI endpoints for the chat widget."""

import logging
import threading
import time
from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from nemo.agent import handle_nemo_message
from nemo.session import nemo_sessions

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/nemo", tags=["Nemo"])

# --- Rate limiter ---------------------------------------------------------
_RATE_LIMIT = 20
_RATE_WINDOW = 60
_MAX_MESSAGES_PER_SESSION = 50
_rate_store: dict[str, list[float]] = defaultdict(list)
_session_creation_store: dict[str, list[float]] = defaultdict(list)
_ip_sessions: dict[str, set[str]] = defaultdict(set)
_rate_lock = threading.Lock()

_MAX_NEW_SESSIONS_PER_IP = 5


def _check_rate_limit(ip: str, session_id: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        timestamps = _rate_store[ip]
        _rate_store[ip] = [t for t in timestamps if now - t < _RATE_WINDOW]
        if len(_rate_store[ip]) >= _RATE_LIMIT:
            raise HTTPException(status_code=429, detail="Too many requests. Please slow down.")
        _rate_store[ip].append(now)

        if session_id not in _ip_sessions[ip]:
            creation_ts = _session_creation_store[ip]
            _session_creation_store[ip] = [t for t in creation_ts if now - t < _RATE_WINDOW]
            if len(_session_creation_store[ip]) >= _MAX_NEW_SESSIONS_PER_IP:
                raise HTTPException(status_code=429, detail="Too many sessions. Please slow down.")
            _session_creation_store[ip].append(now)
            _ip_sessions[ip].add(session_id)


class VisitorInfo(BaseModel):
    name: str | None = None
    phone: str | None = None
    customer_id: str | None = None


class ChatRequest(BaseModel):
    session_id: str
    message: str
    visitor: VisitorInfo | None = None


class ChatResponse(BaseModel):
    reply: str
    state: str
    visitor: VisitorInfo | None = None


@router.post("/chat", response_model=ChatResponse)
def nemo_chat(req: ChatRequest, request: Request, db: Session = Depends(get_db)) -> ChatResponse:
    """Process a visitor chat message through the Nemo agent."""
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip, req.session_id)

    if len(req.message) > 500:
        raise HTTPException(status_code=400, detail="Message too long (max 500 characters).")

    msg_count = nemo_sessions.increment_message_count(req.session_id)
    if msg_count > _MAX_MESSAGES_PER_SESSION:
        raise HTTPException(status_code=429, detail="Session message limit reached. Please start a new conversation.")

    logger.info("Nemo chat: session=%s msg#%d message=%r", req.session_id[:8], msg_count, req.message[:80])

    visitor_dict = None
    if req.visitor and req.visitor.customer_id:
        visitor_dict = {
            "name": req.visitor.name,
            "phone": req.visitor.phone,
            "customer_id": req.visitor.customer_id,
        }

    result = handle_nemo_message(db, req.session_id, req.message, visitor_info=visitor_dict)
    logger.info("Nemo reply: session=%s state=%s", req.session_id[:8], result["state"])

    session = nemo_sessions.get_or_create(req.session_id)
    v = session["visitor"]
    resp_visitor = None
    if v.get("customer_id"):
        resp_visitor = VisitorInfo(name=v["name"], phone=v["phone"], customer_id=v["customer_id"])

    return ChatResponse(reply=result["reply"], state=result["state"], visitor=resp_visitor)


@router.get("/health")
def nemo_health() -> dict:
    return {"status": "ok", "agent": "nemo"}


def _start_cleanup_timer() -> None:
    def _cleanup() -> None:
        try:
            removed = nemo_sessions.cleanup_expired(max_age_minutes=60)
            if removed:
                logger.info("Nemo: cleaned up %d expired sessions", removed)
            now = time.monotonic()
            with _rate_lock:
                for store in (_rate_store, _session_creation_store):
                    stale = [ip for ip, ts in store.items() if all(now - t >= _RATE_WINDOW for t in ts)]
                    for ip in stale:
                        del store[ip]
                        _ip_sessions.pop(ip, None)
        except Exception as e:
            logger.error("Nemo cleanup error: %s", e)
        finally:
            threading.Timer(600, _cleanup).start()

    timer = threading.Timer(600, _cleanup)
    timer.daemon = True
    timer.start()


_start_cleanup_timer()
