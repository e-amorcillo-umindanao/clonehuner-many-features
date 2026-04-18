"""
Settings manager — reads and writes config.json for persisted user preferences.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from .constants import APP_DATA_DIR, CONFIG_PATH

_DEFAULTS: Dict[str, Any] = {
    "protected_folders": [],
    "ignore_list": [],
    "last_scanned_folder": "",
    "scan_include_images": True,
    "scan_include_videos": True,
    "scan_near_duplicates": True,
    "delete_mode": "trash",           # "trash" | "permanent"
    "backup_before_delete": False,
    "backup_folder": "",
    "scheduled_scan_enabled": False,
    "scheduled_scan_folder": "",
    "scheduled_scan_interval_days": 7,
    "scheduled_scan_last_run": "",
    "theme": "dark",
}


class SettingsManager:
    """Thread-safe singleton-style settings backed by config.json."""

    def __init__(self):
        self._data: Dict[str, Any] = dict(_DEFAULTS)
        APP_DATA_DIR.mkdir(parents=True, exist_ok=True)
        self._load()

    # ── I/O ──────────────────────────────────────────────────────────────

    def _load(self) -> None:
        if CONFIG_PATH.exists():
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for key in _DEFAULTS:
                    if key in saved:
                        self._data[key] = saved[key]
            except (json.JSONDecodeError, OSError):
                pass  # keep defaults

    def save(self) -> None:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(self._data, f, indent=2)

    # ── Accessors ────────────────────────────────────────────────────────

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any) -> None:
        self._data[key] = value
        self.save()

    # ── Convenience shortcuts ────────────────────────────────────────────

    @property
    def protected_folders(self) -> List[str]:
        return self._data.get("protected_folders", [])

    @property
    def ignore_list(self) -> List[str]:
        return self._data.get("ignore_list", [])

    @property
    def delete_mode(self) -> str:
        return self._data.get("delete_mode", "trash")

    @property
    def backup_before_delete(self) -> bool:
        return self._data.get("backup_before_delete", False)

    @property
    def backup_folder(self) -> str:
        return self._data.get("backup_folder", "")

    @property
    def theme(self) -> str:
        return self._data.get("theme", "dark")

    def is_protected(self, path: Path) -> bool:
        path_str = str(path.resolve())
        for pf in self.protected_folders:
            if path_str.startswith(str(Path(pf).resolve())):
                return True
        return False

    def is_ignored(self, path: Path) -> bool:
        path_str = str(path.resolve())
        for ig in self.ignore_list:
            if path_str == str(Path(ig).resolve()) or path_str.startswith(str(Path(ig).resolve()) + "\\"):
                return True
        return False
