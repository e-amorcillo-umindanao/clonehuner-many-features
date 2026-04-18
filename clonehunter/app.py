"""
Root application window — layout manager, navigation, and page switching.
"""

from pathlib import Path
from typing import Optional

import customtkinter as ctk

from .ui.toolbar import Toolbar
from .ui.sidebar import Sidebar
from .ui.pages.duplicates_page import DuplicatesPage
from .ui.pages.quality_page import QualityPage
from .ui.pages.organizer_page import OrganizerPage
from .ui.pages.analytics_page import AnalyticsPage
from .ui.pages.history_page import HistoryPage
from .ui.pages.settings_page import SettingsPage
from .ui.pages.converter_page import ConverterPage
from .utils.constants import (
    APP_TITLE, APP_MIN_WIDTH, APP_MIN_HEIGHT,
    DEFAULT_APPEARANCE, DEFAULT_THEME,
)
from .utils.settings_manager import SettingsManager
from .utils.history_manager import HistoryManager
from .core.scanner import ScanResult
from .core.scheduler import ScanScheduler


class App(ctk.CTk):
    """Root window for CloneHunter."""

    def __init__(self):
        super().__init__()

        # ── Shared state ─────────────────────────────────────────────────
        self.settings = SettingsManager()
        self.history = HistoryManager()
        self.scheduler = ScanScheduler(self.settings, self._on_scheduled_scan)

        # ── Window setup ─────────────────────────────────────────────────
        theme = self.settings.theme.title()
        ctk.set_appearance_mode(theme if theme in ("Dark", "Light", "System") else DEFAULT_APPEARANCE)
        ctk.set_default_color_theme(DEFAULT_THEME)
        self.title(APP_TITLE)
        self.minsize(APP_MIN_WIDTH, APP_MIN_HEIGHT)
        self.geometry(f"{APP_MIN_WIDTH}x{APP_MIN_HEIGHT}")

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ── Toolbar (full-width, row 0) ──────────────────────────────────
        self._toolbar = Toolbar(self, on_tab_change=self._switch_page)
        self._toolbar.grid(row=0, column=0, columnspan=2, sticky="ew")

        # ── Sidebar (left, row 1) ────────────────────────────────────────
        self._sidebar = Sidebar(
            self,
            app_root=self,
            settings=self.settings,
            on_scan_complete=self._on_scan_complete,
        )
        self._sidebar.grid(row=1, column=0, sticky="ns")

        # ── Content area (right, row 1) ──────────────────────────────────
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.grid(row=1, column=1, sticky="nsew")
        self._content.grid_columnconfigure(0, weight=1)
        self._content.grid_rowconfigure(0, weight=1)

        # ── Pages (instantiated once, shown/hidden) ──────────────────────
        self._pages = {}
        self._pages["Duplicates"] = DuplicatesPage(self._content, self, self.settings, self.history)
        self._pages["Quality"] = QualityPage(self._content, self, self.settings, self.history)
        self._pages["Organizer"] = OrganizerPage(self._content, self)
        self._pages["Converter"] = ConverterPage(self._content, self, self.settings, self.history)
        self._pages["Analytics"] = AnalyticsPage(self._content, self, self.history)
        self._pages["History"] = HistoryPage(self._content, self, self.history)
        self._pages["Settings"] = SettingsPage(self._content, self, self.settings, self.scheduler)

        for page in self._pages.values():
            page.grid(row=0, column=0, sticky="nsew")

        self._active_page = "Duplicates"
        self._switch_page("Duplicates")

        # Start scheduler
        self.scheduler.start()

    # ── Page switching ───────────────────────────────────────────────────

    def _switch_page(self, name: str):
        for pname, page in self._pages.items():
            if pname == name:
                page.tkraise()
        self._active_page = name
        # Refresh history page when switching to it
        if name == "History":
            self._pages["History"].refresh()

    # ── Scan completion ──────────────────────────────────────────────────

    def _on_scan_complete(self, result: ScanResult, dry_run: bool):
        self._pages["Duplicates"].show_results(result, dry_run)
        self._pages["Analytics"].show_results(result)

        if result.quality_report:
            self._pages["Quality"].show_results(result.quality_report)

        # Switch to duplicates page
        self._switch_page("Duplicates")
        self._toolbar._select_tab("Duplicates")

    # ── Scheduled scan trigger ───────────────────────────────────────────

    def _on_scheduled_scan(self, folder: Path):
        """Triggered by the scheduler in the background."""
        from .core.scanner import run_scan
        result = run_scan(
            folders=[folder],
            settings=self.settings,
            include_images=True,
            include_videos=True,
            near_duplicates=True,
        )
        self.after(0, self._on_scan_complete, result, False)

    # ── Undo ─────────────────────────────────────────────────────────────

    def undo_last_delete(self):
        entry = self.history.get_last_session_entry()
        if entry:
            ok, msg = self.history.undo(entry)
            from .ui.widgets.confirm_dialog import ConfirmDialog
            ConfirmDialog(
                self, title="Undo", message=msg,
                confirm_text="OK", cancel_text="",
                confirm_color="#2ea44f" if ok else "#b33a3a",
            ).get_result()
