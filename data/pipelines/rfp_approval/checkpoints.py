"""SQLite checkpointer for approval runs. Tests close it between cases."""

from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from langgraph.checkpoint.sqlite import SqliteSaver

_conn: sqlite3.Connection | None = None
_saver: SqliteSaver | None = None


def checkpoint_dir() -> Path:
    raw = os.getenv("RFP_APPROVAL_STATE_DIR", "").strip()
    if raw:
        return Path(raw)
    return Path(__file__).resolve().parents[3] / "data" / "state" / "rfp_approval"


def get_saver() -> SqliteSaver:
    global _conn, _saver
    if _saver is not None:
        return _saver
    directory = checkpoint_dir()
    directory.mkdir(parents=True, exist_ok=True)
    _conn = sqlite3.connect(directory / "checkpoints.sqlite", check_same_thread=False)
    _saver = SqliteSaver(_conn)
    setup = getattr(_saver, "setup", None)
    if callable(setup):
        setup()
    return _saver


def reset_checkpointer() -> None:
    global _conn, _saver
    if _conn is not None:
        _conn.close()
    _conn = None
    _saver = None
