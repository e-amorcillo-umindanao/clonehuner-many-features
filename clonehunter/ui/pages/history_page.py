"""
History Page — delete history log, undo support, savings summary.
"""

from datetime import datetime
from pathlib import Path
from typing import Optional

import customtkinter as ctk

from ..widgets.confirm_dialog import ConfirmDialog
from ...utils.history_manager import HistoryManager, HistoryEntry
from ...utils.file_utils import human_size


class HistoryPage(ctk.CTkFrame):
    """Scrollable delete history with undo and filtering."""

    def __init__(self, master, app_root, history: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self._history = history
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # ── Summary bar ──────────────────────────────────────────────────
        summary = ctk.CTkFrame(self, fg_color="transparent")
        summary.grid(row=0, column=0, sticky="ew", padx=12, pady=(12, 4))
        summary.grid_columnconfigure(3, weight=1)

        self._total_label = ctk.CTkLabel(summary, text="", font=ctk.CTkFont(size=13, weight="bold"))
        self._total_label.grid(row=0, column=0, padx=(0, 16))
        self._freed_label = ctk.CTkLabel(summary, text="", font=ctk.CTkFont(size=13))
        self._freed_label.grid(row=0, column=1, padx=(0, 16))
        self._last_label = ctk.CTkLabel(summary, text="", font=ctk.CTkFont(size=12), text_color="gray")
        self._last_label.grid(row=0, column=2)

        ctk.CTkButton(
            summary, text="Clear History", width=120, height=30,
            fg_color="transparent", border_width=1,
            command=self._clear_history,
        ).grid(row=0, column=4, padx=(8, 0))

        # ── Filter bar ───────────────────────────────────────────────────
        fbar = ctk.CTkFrame(self, fg_color="transparent")
        fbar.grid(row=1, column=0, sticky="ew", padx=12, pady=4)

        ctk.CTkLabel(fbar, text="Filter:", font=ctk.CTkFont(size=12)).pack(side="left", padx=(0, 4))
        self._filter_mode = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(fbar, values=["all", "trash", "permanent"], variable=self._filter_mode, width=110, command=lambda _: self.refresh()).pack(side="left", padx=4)

        # ── Table ────────────────────────────────────────────────────────
        self._scroll = ctk.CTkScrollableFrame(self)
        self._scroll.grid(row=2, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self._scroll.grid_columnconfigure(1, weight=1)

        self.refresh()

    def refresh(self):
        """Rebuild the table from history data."""
        for w in self._scroll.winfo_children():
            w.destroy()

        # Summary
        self._total_label.configure(text=f"Total deleted: {self._history.total_files_deleted}")
        self._freed_label.configure(text=f"Space freed: {human_size(self._history.total_space_freed)}")
        self._last_label.configure(text=f"Last: {self._history.most_recent_date[:16] if self._history.most_recent_date != 'Never' else 'Never'}")

        # Header row
        headers = ["Date", "File Name", "Size", "Mode", "Actions"]
        for col, h in enumerate(headers):
            ctk.CTkLabel(
                self._scroll, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col, padx=6, pady=4, sticky="w")

        filter_mode = self._filter_mode.get()
        entries = self._history.entries[::-1]  # newest first
        if filter_mode != "all":
            entries = [e for e in entries if e.delete_mode == filter_mode]

        for idx, entry in enumerate(entries[:200], start=1):
            ts = entry.timestamp[:16].replace("T", " ") if entry.timestamp else ""
            name = Path(entry.file_path).name
            display_name = (name[:30] + "…") if len(name) > 30 else name

            ctk.CTkLabel(self._scroll, text=ts, font=ctk.CTkFont(size=11)).grid(row=idx, column=0, padx=6, pady=2, sticky="w")
            ctk.CTkLabel(self._scroll, text=display_name, font=ctk.CTkFont(size=11)).grid(row=idx, column=1, padx=6, pady=2, sticky="w")
            ctk.CTkLabel(self._scroll, text=human_size(entry.file_size), font=ctk.CTkFont(size=11)).grid(row=idx, column=2, padx=6, pady=2, sticky="w")
            ctk.CTkLabel(self._scroll, text=entry.delete_mode, font=ctk.CTkFont(size=11)).grid(row=idx, column=3, padx=6, pady=2, sticky="w")

            can = self._history.can_undo(entry)
            btn = ctk.CTkButton(
                self._scroll, text="Undo", width=60, height=24,
                fg_color="#2ea44f" if can else "gray",
                state="normal" if can else "disabled",
                command=lambda e=entry: self._undo(e),
            )
            btn.grid(row=idx, column=4, padx=6, pady=2)

        if not entries:
            ctk.CTkLabel(
                self._scroll, text="No history yet", text_color="gray",
                font=ctk.CTkFont(size=14),
            ).grid(row=1, column=0, columnspan=5, pady=60)

    def _undo(self, entry: HistoryEntry):
        ok, msg = self._history.undo(entry)
        dlg = ConfirmDialog(
            self._app, title="Undo Result",
            message=msg, confirm_text="OK", cancel_text="",
            confirm_color="#2ea44f" if ok else "#b33a3a",
        )
        dlg.get_result()
        self.refresh()

    def _clear_history(self):
        dlg = ConfirmDialog(self._app, message="Clear all delete history?")
        if dlg.get_result():
            self._history.clear()
            self.refresh()
