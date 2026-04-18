"""
Delete history log and undo functionality.
Persists to ~/.clonehunter/history.json.
"""

import json
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from .constants import APP_DATA_DIR, HISTORY_PATH, HISTORY_MAX_ENTRIES


class HistoryEntry:
    """One recorded deletion."""

    def __init__(
        self,
        file_path: str,
        file_size: int,
        delete_mode: str,
        backup_path: str = "",
        session_id: str = "",
        timestamp: str = "",
        uid: str = "",
    ):
        self.uid = uid or str(uuid.uuid4())
        self.timestamp = timestamp or datetime.now().isoformat()
        self.file_path = file_path
        self.file_size = file_size
        self.delete_mode = delete_mode  # "trash" | "permanent"
        self.backup_path = backup_path
        self.session_id = session_id

    def to_dict(self) -> Dict[str, Any]:
        return {
            "uid": self.uid,
            "timestamp": self.timestamp,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "delete_mode": self.delete_mode,
            "backup_path": self.backup_path,
            "session_id": self.session_id,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "HistoryEntry":
        return cls(
            file_path=d["file_path"],
            file_size=d.get("file_size", 0),
            delete_mode=d.get("delete_mode", "permanent"),
            backup_path=d.get("backup_path", ""),
            session_id=d.get("session_id", ""),
            timestamp=d.get("timestamp", ""),
            uid=d.get("uid", ""),
        )


class HistoryManager:
    """Manages the deletion history log and supports undo operations."""

    def __init__(self):
        self._entries: List[HistoryEntry] = []
        self._session_id = str(uuid.uuid4())
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._load()

    # ── Persistence ──────────────────────────────────────────────────────

    def _load(self) -> None:
        if HISTORY_PATH.exists():
            try:
                with open(HISTORY_PATH, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self._entries = [HistoryEntry.from_dict(d) for d in data]
            except (json.JSONDecodeError, OSError):
                self._entries = []

    def _save(self) -> None:
        with open(HISTORY_PATH, "w", encoding="utf-8") as f:
            json.dump([e.to_dict() for e in self._entries], f, indent=2)

    # ── Public API ───────────────────────────────────────────────────────

    def record(self, file_path: str, file_size: int, delete_mode: str, backup_path: str = "") -> None:
        entry = HistoryEntry(
            file_path=file_path,
            file_size=file_size,
            delete_mode=delete_mode,
            backup_path=backup_path,
            session_id=self._session_id,
        )
        self._entries.append(entry)
        # Trim old entries
        if len(self._entries) > HISTORY_MAX_ENTRIES:
            self._entries = self._entries[-HISTORY_MAX_ENTRIES:]
        self._save()

    @property
    def entries(self) -> List[HistoryEntry]:
        return list(self._entries)

    @property
    def total_files_deleted(self) -> int:
        return len(self._entries)

    @property
    def total_space_freed(self) -> int:
        return sum(e.file_size for e in self._entries)

    @property
    def most_recent_date(self) -> str:
        if self._entries:
            return self._entries[-1].timestamp
        return "Never"

    def can_undo(self, entry: HistoryEntry) -> bool:
        """Check if an entry can be undone (backup exists or was trashed)."""
        if entry.backup_path and Path(entry.backup_path).exists():
            return True
        if entry.delete_mode == "trash":
            return True  # best-effort; OS trash APIs vary
        return False

    def undo(self, entry: HistoryEntry) -> tuple[bool, str]:
        """Attempt to restore a deleted file. Returns (success, message)."""
        import shutil
        original = Path(entry.file_path)
        if entry.backup_path and Path(entry.backup_path).exists():
            try:
                original.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(entry.backup_path, original)
                self._entries = [e for e in self._entries if e.uid != entry.uid]
                self._save()
                return True, f"Restored from backup to {original}"
            except Exception as exc:
                return False, str(exc)
        if entry.delete_mode == "trash":
            return False, "File is in system trash — please restore manually from the Recycle Bin."
        return False, "No backup available and file was permanently deleted."

    def get_last_session_entry(self) -> Optional[HistoryEntry]:
        """Return the most recent entry from the current session."""
        for entry in reversed(self._entries):
            if entry.session_id == self._session_id:
                return entry
        return None

    def clear(self) -> None:
        self._entries.clear()
        self._save()
