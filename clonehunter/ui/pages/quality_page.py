"""
Quality Page — corrupted, low quality, blurry, and screenshot detection results.
"""

from pathlib import Path
from typing import List, Optional, Set

import customtkinter as ctk

from ..widgets.confirm_dialog import ConfirmDialog
from ...core.quality_analyzer import QualityReport, QualityIssue
from ...core.thumbnail import generate_thumbnail
from ...utils.file_utils import (
    get_file_size_str, get_file_size_bytes, human_size,
    safe_delete, open_in_explorer,
)
from ...utils.settings_manager import SettingsManager
from ...utils.history_manager import HistoryManager


class _IssueList(ctk.CTkFrame):
    """Scrollable list for one quality category."""

    def __init__(self, master, category: str, issues: List[QualityIssue],
                 settings: SettingsManager, history: HistoryManager,
                 app_root, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        self._settings = settings
        self._history = history
        self._app = app_root
        self._check_vars = {}

        # Summary
        ctk.CTkLabel(
            self, text=f"{len(issues)} file(s) found",
            font=ctk.CTkFont(size=13, weight="bold"), anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))

        btn = ctk.CTkButton(
            self, text="🗑 Delete Selected", width=140, height=30,
            fg_color="#b33a3a", hover_color="#992d2d",
            command=self._delete_selected,
        )
        btn.grid(row=0, column=1, padx=8, pady=(8, 4))

        scroll = ctk.CTkScrollableFrame(self)
        scroll.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=4, pady=4)
        scroll.grid_columnconfigure(0, weight=1)

        for idx, issue in enumerate(issues):
            card = ctk.CTkFrame(scroll, corner_radius=8, border_width=1)
            card.grid(row=idx, column=0, sticky="ew", pady=3, padx=4)
            card.grid_columnconfigure(1, weight=1)

            # Thumbnail
            try:
                thumb = generate_thumbnail(issue.path, (80, 60))
                lbl = ctk.CTkLabel(card, image=thumb, text="")
                lbl.grid(row=0, column=0, rowspan=2, padx=6, pady=6)
                card._thumb = thumb
            except Exception:
                ctk.CTkLabel(card, text="?", width=80, height=60).grid(row=0, column=0, rowspan=2, padx=6, pady=6)

            # Info
            ctk.CTkLabel(
                card, text=issue.path.name, font=ctk.CTkFont(size=12, weight="bold"), anchor="w",
            ).grid(row=0, column=1, sticky="w", padx=4)
            detail = f"{get_file_size_str(issue.path)}  •  {issue.detail}" if issue.detail else get_file_size_str(issue.path)
            ctk.CTkLabel(
                card, text=detail, font=ctk.CTkFont(size=11), text_color="gray", anchor="w",
            ).grid(row=1, column=1, sticky="w", padx=4)

            # Checkbox
            var = ctk.BooleanVar(value=False)
            self._check_vars[issue.path] = var
            ctk.CTkCheckBox(card, text="", variable=var, width=24).grid(row=0, column=2, rowspan=2, padx=8)

            # Open folder
            ctk.CTkButton(
                card, text="📂", width=28, height=26,
                fg_color="transparent", border_width=1,
                command=lambda p=issue.path: open_in_explorer(p),
            ).grid(row=0, column=3, rowspan=2, padx=(0, 8))

    def _delete_selected(self):
        sel = {p for p, v in self._check_vars.items() if v.get()}
        if not sel:
            return
        total = sum(get_file_size_bytes(p) for p in sel)
        mode = self._settings.delete_mode
        dlg = ConfirmDialog(
            self._app, title="Confirm",
            message=f"Delete {len(sel)} file(s) ({human_size(total)})?\nMode: {mode}",
        )
        if not dlg.get_result():
            return
        for fp in sel:
            ok, _ = safe_delete(fp, mode)
            if ok:
                self._history.record(str(fp), get_file_size_bytes(fp), mode)


class QualityPage(ctk.CTkFrame):
    """Tabbed quality analysis results view."""

    def __init__(self, master, app_root, settings: SettingsManager, history: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self._settings = settings
        self._history = history
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._tab_view = ctk.CTkTabview(self)
        self._tab_view.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        # Add placeholder tabs
        for name in ["Corrupted", "Low Quality", "Blurry", "Screenshots"]:
            tab = self._tab_view.add(name)
            tab.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)
            ctk.CTkLabel(tab, text="Run a quality scan to see results", text_color="gray").grid(pady=60)

    def show_results(self, report: QualityReport):
        categories = [
            ("Corrupted", report.corrupted),
            ("Low Quality", report.low_quality),
            ("Blurry", report.blurry),
            ("Screenshots", report.screenshots),
        ]
        for name, issues in categories:
            tab = self._tab_view.tab(name)
            for w in tab.winfo_children():
                w.destroy()
            tab.grid_columnconfigure(0, weight=1)
            tab.grid_rowconfigure(0, weight=1)
            il = _IssueList(tab, name, issues, self._settings, self._history, self._app)
            il.grid(row=0, column=0, sticky="nsew")
