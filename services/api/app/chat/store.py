"""Chat sessions for the compliance assistant. They stay in this API process."""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone

AGENT_ID = "compliance_assistant"
MAX_TEXT = 1000


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _session_id() -> str:
    return "chat_" + uuid.uuid4().hex[:8]


def _message_id() -> str:
    return "msg_" + uuid.uuid4().hex[:8]


@dataclass
class ChatMessage:
    message_id: str
    role: str
    text: str
    status: str
    sequence: int = 0


@dataclass
class ChatSession:
    session_id: str
    agent_id: str
    user_id: str
    status: str
    created_at: str
    thread_id: str
    messages: list[ChatMessage] = field(default_factory=list)


class ChatStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: dict[str, ChatSession] = {}

    def reset(self) -> None:
        with self._lock:
            self._sessions.clear()

    def create(self, user_id: str) -> ChatSession:
        session_id = _session_id()
        session = ChatSession(
            session_id=session_id,
            agent_id=AGENT_ID,
            user_id=user_id,
            status="active",
            created_at=_now(),
            thread_id=session_id,
        )
        with self._lock:
            self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> ChatSession | None:
        with self._lock:
            return self._sessions.get(session_id)

    def public(self, session: ChatSession) -> dict:
        with self._lock:
            return {
                "session_id": session.session_id,
                "thread_id": session.thread_id,
                "agent_id": session.agent_id,
                "user_id": session.user_id,
                "status": session.status,
                "created_at": session.created_at,
                "messages": [
                    {
                        "message_id": message.message_id,
                        "role": message.role,
                        "text": message.text,
                        "status": message.status,
                        "sequence": message.sequence,
                    }
                    for message in session.messages
                ],
            }

    def add_message(self, session_id: str, role: str, text: str, status: str) -> ChatMessage | None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            message = ChatMessage(
                message_id=_message_id(),
                role=role,
                text=text,
                status=status,
            )
            session.messages.append(message)
            if role == "user":
                session.status = "active"
            return message

    def append_token(self, session_id: str, message_id: str, token: str) -> int | None:
        with self._lock:
            message = self._find(session_id, message_id)
            if message is None or message.status != "streaming":
                return None
            message.text += token
            message.sequence += 1
            return message.sequence

    def mark(self, session_id: str, message_id: str, status: str) -> ChatMessage | None:
        with self._lock:
            session = self._sessions.get(session_id)
            message = self._find(session_id, message_id)
            if session is None or message is None:
                return None
            message.status = status
            if status == "interrupted":
                session.status = "interrupted"
            elif status == "complete":
                session.status = "active"
            return message

    def message_text(self, session_id: str, message_id: str) -> str:
        with self._lock:
            message = self._find(session_id, message_id)
            return "" if message is None else message.text

    def _find(self, session_id: str, message_id: str) -> ChatMessage | None:
        session = self._sessions.get(session_id)
        if session is None:
            return None
        for message in session.messages:
            if message.message_id == message_id:
                return message
        return None


store = ChatStore()
