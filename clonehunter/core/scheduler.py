"""
Scheduled scan management using the `schedule` library.
Runs in a background daemon thread.
"""

import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

import schedule

from ..utils.settings_manager import SettingsManager


class ScanScheduler:
    """Manages periodic background scans."""

    def __init__(self, settings: SettingsManager, on_scan_trigger: Callable[[Path], None]):
        self._settings = settings
        self._on_scan_trigger = on_scan_trigger
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._scheduler = schedule.Scheduler()

    def start(self) -> None:
        """Start the scheduler daemon if enabled in settings."""
        if not self._settings.get("scheduled_scan_enabled"):
            return

        folder = self._settings.get("scheduled_scan_folder", "")
        interval = self._settings.get("scheduled_scan_interval_days", 7)
        if not folder:
            return

        self._stop_event.clear()
        self._scheduler.clear()
        self._scheduler.every(interval).days.do(self._trigger, Path(folder))

        self._thread = threading.Thread(target=self._run_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        self._scheduler.clear()

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            self._scheduler.run_pending()
            time.sleep(60)  # check every minute

    def _trigger(self, folder: Path) -> None:
        self._settings.set("scheduled_scan_last_run", datetime.now().isoformat())
        self._on_scan_trigger(folder)

    @property
    def next_run(self) -> Optional[str]:
        jobs = self._scheduler.get_jobs()
        if jobs:
            nr = jobs[0].next_run
            if nr:
                return nr.strftime("%Y-%m-%d %H:%M")
        return None
