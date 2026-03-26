"""Nemo session manager — lightweight in-memory session store."""

import threading
from datetime import datetime
from typing import Any


class NemoSession:
    """In-memory session store for Nemo demo chat sessions."""

    def __init__(self) -> None:
        self._store: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def get_or_create(self, session_id: str) -> dict[str, Any]:
        with self._lock:
            if session_id not in self._store:
                self._store[session_id] = {
                    "current_state": "GREETING",
                    "visitor": {
                        "name": None,
                        "phone": None,
                        "customer_id": None,
                    },
                    "data": {
                        "selected_date": None,
                        "selected_slot": None,
                        "selected_doctor_id": None,
                        "appointment_id": None,
                        "intent": None,
                    },
                    "clinic_context": None,
                    "clinic_id": None,
                    "history": [],
                    "message_count": 0,
                    "created_at": datetime.utcnow(),
                    "last_activity": datetime.utcnow(),
                }
            self._store[session_id]["last_activity"] = datetime.utcnow()
            return self._store[session_id]

    def increment_message_count(self, session_id: str) -> int:
        with self._lock:
            session = self._store.get(session_id)
            if session:
                session["message_count"] = session.get("message_count", 0) + 1
                return session["message_count"]
            return 0

    def append_history(self, session_id: str, role: str, content: str) -> None:
        with self._lock:
            session = self._store.get(session_id)
            if session:
                session["history"].append({
                    "role": role,
                    "content": content,
                    "timestamp": datetime.utcnow().strftime("%H:%M"),
                })

    def update_state(self, session_id: str, state: str) -> None:
        with self._lock:
            session = self._store.get(session_id)
            if session:
                session["current_state"] = state

    def update_visitor(self, session_id: str, **kwargs: Any) -> None:
        with self._lock:
            session = self._store.get(session_id)
            if session:
                for key, value in kwargs.items():
                    if key in session["visitor"]:
                        session["visitor"][key] = value

    def update_data(self, session_id: str, **kwargs: Any) -> None:
        with self._lock:
            session = self._store.get(session_id)
            if session:
                for key, value in kwargs.items():
                    if key in session["data"]:
                        session["data"][key] = value

    def format_history(self, session_id: str, last_n: int = 10) -> str:
        with self._lock:
            session = self._store.get(session_id)
            if not session or not session["history"]:
                return "(no prior messages)"
            recent = session["history"][-last_n:]
            lines = []
            for msg in recent:
                role = "Nemo" if msg["role"] == "assistant" else "Visitor"
                lines.append(f"{role}: {msg['content']}")
            return "\n".join(lines)

    def parse_state(self, response: str) -> str | None:
        for line in reversed(response.strip().splitlines()):
            line = line.strip()
            if line.upper().startswith("STATE:"):
                return line.split(":", 1)[1].strip().upper()
        return None

    def extract_message(self, response: str) -> str:
        lines = response.strip().splitlines()
        filtered = []
        for line in lines:
            if line.strip().upper().startswith("STATE:"):
                continue
            filtered.append(line)
        return "\n".join(filtered).strip()

    def cleanup_expired(self, max_age_minutes: int = 60) -> int:
        now = datetime.utcnow()
        expired = []
        with self._lock:
            for sid, session in self._store.items():
                age = (now - session["last_activity"]).total_seconds() / 60
                if age > max_age_minutes:
                    expired.append(sid)
            for sid in expired:
                del self._store[sid]
        return len(expired)


# Singleton instance
nemo_sessions = NemoSession()
