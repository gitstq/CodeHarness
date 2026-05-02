"""
Session management for CodeHarness.

Handles conversation history, session persistence, and cost tracking.
"""

import json
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from .backends import Message, TokenUsage


@dataclass
class CostRecord:
    """Records token usage and cost for a single API call."""
    timestamp: float = 0.0
    model: str = ""
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class Session:
    """Represents a coding session with conversation history and cost tracking."""
    id: str = ""
    title: str = "Untitled Session"
    created_at: float = 0.0
    updated_at: float = 0.0
    messages: List[Dict[str, Any]] = field(default_factory=list)
    cost_records: List[Dict[str, Any]] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def total_cost(self) -> float:
        return sum(r.get("cost_usd", 0) for r in self.cost_records)

    @property
    def total_tokens(self) -> int:
        return sum(r.get("total_tokens", 0) for r in self.cost_records)

    @property
    def message_count(self) -> int:
        return len([m for m in self.messages if m.get("role") in ("user", "assistant")])


class SessionManager:
    """Manages coding sessions with persistence."""

    def __init__(self, session_dir: str = ".codeharness/sessions"):
        self.session_dir = Path(session_dir)
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self._current_session: Optional[Session] = None

    def create_session(self, title: str = "", session_id: str = "") -> Session:
        """Create a new coding session."""
        if not session_id:
            session_id = f"session_{int(time.time())}"

        session = Session(
            id=session_id,
            title=title or f"Session {session_id[-6:]}",
            created_at=time.time(),
            updated_at=time.time(),
        )
        self._current_session = session
        return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Load a session from disk."""
        path = self.session_dir / f"{session_id}.json"
        if not path.exists():
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return Session(**data)
        except Exception:
            return None

    def save_session(self, session: Optional[Session] = None) -> bool:
        """Save a session to disk."""
        session = session or self._current_session
        if not session:
            return False

        session.updated_at = time.time()
        path = self.session_dir / f"{session.id}.json"

        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(asdict(session), f, indent=2, ensure_ascii=False, default=str)
            return True
        except Exception:
            return False

    def list_sessions(self) -> List[Dict[str, Any]]:
        """List all saved sessions."""
        sessions = []
        for path in sorted(self.session_dir.glob("session_*.json"), reverse=True):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                sessions.append({
                    "id": data.get("id", ""),
                    "title": data.get("title", ""),
                    "created_at": data.get("created_at", 0),
                    "updated_at": data.get("updated_at", 0),
                    "message_count": len([m for m in data.get("messages", []) if m.get("role") in ("user", "assistant")]),
                    "total_cost": sum(r.get("cost_usd", 0) for r in data.get("cost_records", [])),
                })
            except Exception:
                continue
        return sessions

    def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        path = self.session_dir / f"{session_id}.json"
        if path.exists():
            path.unlink()
            return True
        return False

    def add_message(self, role: str, content: str, session: Optional[Session] = None) -> None:
        """Add a message to the current session."""
        session = session or self._current_session
        if not session:
            return

        session.messages.append({
            "role": role,
            "content": content,
            "timestamp": time.time(),
        })

    def add_cost_record(self, usage: TokenUsage, model: str,
                        cost_rates: Dict[str, float],
                        session: Optional[Session] = None) -> None:
        """Record token usage and cost."""
        session = session or self._current_session
        if not session:
            return

        cost = (
            usage.prompt_tokens / 1000 * cost_rates.get("input", 0) +
            usage.completion_tokens / 1000 * cost_rates.get("output", 0)
        )

        record = CostRecord(
            timestamp=time.time(),
            model=model,
            prompt_tokens=usage.prompt_tokens,
            completion_tokens=usage.completion_tokens,
            total_tokens=usage.total_tokens,
            cost_usd=cost,
        )
        session.cost_records.append(asdict(record))

    def get_messages(self, session: Optional[Session] = None) -> List[Message]:
        """Get messages as Message objects for the LLM."""
        session = session or self._current_session
        if not session:
            return []

        messages = []
        for m in session.messages:
            if m.get("role") in ("user", "assistant"):
                messages.append(Message(role=m["role"], content=m["content"]))
        return messages

    @property
    def current_session(self) -> Optional[Session]:
        return self._current_session

    @current_session.setter
    def current_session(self, session: Session) -> None:
        self._current_session = session
