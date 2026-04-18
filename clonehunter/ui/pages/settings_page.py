"""
Settings Page — delete behavior, protected folders, ignore list, 
scheduled scans, and appearance.
"""

from pathlib import Path
from tkinter import filedialog

import customtkinter as ctk

from ...utils.settings_manager import SettingsManager
from ...core.scheduler import ScanScheduler


class SettingsPage(ctk.CTkFrame):
    """Full settings panel with multiple sections."""

    def __init__(self, master, app_root, settings: SettingsManager,
                 scheduler: ScanScheduler, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self._settings = settings
        self._scheduler = scheduler
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        scroll = ctk.CTkScrollableFrame(self)
        scroll.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        scroll.grid_columnconfigure(0, weight=1)

        row = 0

        # ── Delete Behavior ──────────────────────────────────────────────
        row = self._section(scroll, "Delete Behavior", row)

        self._mode_var = ctk.StringVar(value=settings.delete_mode)
        ctk.CTkRadioButton(scroll, text="Move to Trash (recommended)", variable=self._mode_var, value="trash", command=self._save_mode).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1
        ctk.CTkRadioButton(scroll, text="Permanently Delete", variable=self._mode_var, value="permanent", command=self._save_mode).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1

        self._backup_var = ctk.BooleanVar(value=settings.backup_before_delete)
        ctk.CTkCheckBox(scroll, text="Backup files before deleting", variable=self._backup_var, command=self._save_backup).grid(row=row, column=0, padx=24, pady=8, sticky="w")
        row += 1

        backup_row = ctk.CTkFrame(scroll, fg_color="transparent")
        backup_row.grid(row=row, column=0, sticky="ew", padx=24, pady=(0, 12))
        ctk.CTkLabel(backup_row, text="Backup folder:", font=ctk.CTkFont(size=12)).pack(side="left")
        self._backup_path_var = ctk.StringVar(value=settings.backup_folder)
        ctk.CTkEntry(backup_row, textvariable=self._backup_path_var, state="disabled", width=300).pack(side="left", padx=8)
        ctk.CTkButton(backup_row, text="Browse", width=70, command=self._browse_backup).pack(side="left")
        row += 1

        # ── Protected Folders ────────────────────────────────────────────
        row = self._section(scroll, "Protected Folders", row)
        ctk.CTkLabel(scroll, text="Files in these folders will never be modified or deleted.", font=ctk.CTkFont(size=11), text_color="gray").grid(row=row, column=0, padx=24, pady=(0, 4), sticky="w")
        row += 1

        self._prot_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        self._prot_frame.grid(row=row, column=0, sticky="ew", padx=24, pady=4)
        row += 1
        self._rebuild_protected()

        ctk.CTkButton(scroll, text="+ Add Folder", width=120, command=self._add_protected).grid(row=row, column=0, padx=24, pady=(0, 12), sticky="w")
        row += 1

        # ── Ignore List ──────────────────────────────────────────────────
        row = self._section(scroll, "Ignore List", row)
        ctk.CTkLabel(scroll, text="These paths are skipped during scans.", font=ctk.CTkFont(size=11), text_color="gray").grid(row=row, column=0, padx=24, pady=(0, 4), sticky="w")
        row += 1

        self._ign_frame = ctk.CTkFrame(scroll, fg_color="transparent")
        self._ign_frame.grid(row=row, column=0, sticky="ew", padx=24, pady=4)
        row += 1
        self._rebuild_ignore()

        ign_btns = ctk.CTkFrame(scroll, fg_color="transparent")
        ign_btns.grid(row=row, column=0, padx=24, pady=(0, 12), sticky="w")
        ctk.CTkButton(ign_btns, text="+ Add Folder", width=110, command=lambda: self._add_ignore("folder")).pack(side="left", padx=(0, 6))
        ctk.CTkButton(ign_btns, text="+ Add File", width=100, command=lambda: self._add_ignore("file")).pack(side="left")
        row += 1

        # ── Scheduled Scans ──────────────────────────────────────────────
        row = self._section(scroll, "Scheduled Scans", row)

        self._sched_var = ctk.BooleanVar(value=settings.get("scheduled_scan_enabled"))
        ctk.CTkCheckBox(scroll, text="Enable Scheduled Scans", variable=self._sched_var, command=self._save_schedule).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1

        sched_row = ctk.CTkFrame(scroll, fg_color="transparent")
        sched_row.grid(row=row, column=0, padx=24, pady=4, sticky="ew")
        ctk.CTkLabel(sched_row, text="Folder:").pack(side="left")
        self._sched_folder = ctk.StringVar(value=settings.get("scheduled_scan_folder", ""))
        ctk.CTkEntry(sched_row, textvariable=self._sched_folder, state="disabled", width=250).pack(side="left", padx=8)
        ctk.CTkButton(sched_row, text="Browse", width=70, command=self._browse_sched).pack(side="left")
        row += 1

        freq_row = ctk.CTkFrame(scroll, fg_color="transparent")
        freq_row.grid(row=row, column=0, padx=24, pady=4, sticky="ew")
        ctk.CTkLabel(freq_row, text="Frequency:").pack(side="left")
        self._sched_interval = ctk.StringVar(value=str(settings.get("scheduled_scan_interval_days", 7)))
        ctk.CTkOptionMenu(freq_row, values=["1", "7", "30"], variable=self._sched_interval, width=80, command=lambda _: self._save_schedule()).pack(side="left", padx=8)
        ctk.CTkLabel(freq_row, text="day(s)").pack(side="left")
        row += 1

        last_run = settings.get("scheduled_scan_last_run", "Never")
        next_run = scheduler.next_run or "Not scheduled"
        self._sched_info = ctk.CTkLabel(scroll, text=f"Last: {last_run[:16] if last_run else 'Never'}  |  Next: {next_run}", font=ctk.CTkFont(size=11), text_color="gray")
        self._sched_info.grid(row=row, column=0, padx=24, pady=(0, 12), sticky="w")
        row += 1

        # ── Appearance ───────────────────────────────────────────────────
        row = self._section(scroll, "Appearance", row)

        theme_row = ctk.CTkFrame(scroll, fg_color="transparent")
        theme_row.grid(row=row, column=0, padx=24, pady=4, sticky="ew")
        ctk.CTkLabel(theme_row, text="Theme:").pack(side="left")
        self._theme_var = ctk.StringVar(value=settings.theme.title())
        ctk.CTkOptionMenu(
            theme_row, values=["Dark", "Light", "System"],
            variable=self._theme_var, width=100,
            command=self._apply_theme,
        ).pack(side="left", padx=8)
        row += 1

    # ── Helpers ──────────────────────────────────────────────────────────

    def _section(self, parent, title: str, row: int) -> int:
        ctk.CTkLabel(parent, text=title, font=ctk.CTkFont(size=15, weight="bold")).grid(row=row, column=0, padx=12, pady=(16, 6), sticky="w")
        return row + 1

    # Delete behavior
    def _save_mode(self):
        self._settings.set("delete_mode", self._mode_var.get())

    def _save_backup(self):
        self._settings.set("backup_before_delete", self._backup_var.get())

    def _browse_backup(self):
        f = filedialog.askdirectory()
        if f:
            self._backup_path_var.set(f)
            self._settings.set("backup_folder", f)

    # Protected folders
    def _rebuild_protected(self):
        for w in self._prot_frame.winfo_children():
            w.destroy()
        for idx, pf in enumerate(self._settings.protected_folders):
            row = ctk.CTkFrame(self._prot_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=f"🔒 {pf}", font=ctk.CTkFont(size=11), anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkButton(row, text="✗", width=28, height=24, fg_color="transparent", border_width=1, command=lambda i=idx: self._remove_protected(i)).pack(side="right")

    def _add_protected(self):
        f = filedialog.askdirectory()
        if f:
            lst = self._settings.protected_folders
            lst.append(f)
            self._settings.set("protected_folders", lst)
            self._rebuild_protected()

    def _remove_protected(self, idx: int):
        lst = self._settings.protected_folders
        if 0 <= idx < len(lst):
            lst.pop(idx)
            self._settings.set("protected_folders", lst)
            self._rebuild_protected()

    # Ignore list
    def _rebuild_ignore(self):
        for w in self._ign_frame.winfo_children():
            w.destroy()
        for idx, ig in enumerate(self._settings.ignore_list):
            row = ctk.CTkFrame(self._ign_frame, fg_color="transparent")
            row.pack(fill="x", pady=1)
            ctk.CTkLabel(row, text=f"🚫 {ig}", font=ctk.CTkFont(size=11), anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkButton(row, text="✗", width=28, height=24, fg_color="transparent", border_width=1, command=lambda i=idx: self._remove_ignore(i)).pack(side="right")

    def _add_ignore(self, kind: str):
        if kind == "folder":
            p = filedialog.askdirectory()
        else:
            p = filedialog.askopenfilename()
        if p:
            lst = self._settings.ignore_list
            lst.append(p)
            self._settings.set("ignore_list", lst)
            self._rebuild_ignore()

    def _remove_ignore(self, idx: int):
        lst = self._settings.ignore_list
        if 0 <= idx < len(lst):
            lst.pop(idx)
            self._settings.set("ignore_list", lst)
            self._rebuild_ignore()

    # Schedule
    def _save_schedule(self):
        self._settings.set("scheduled_scan_enabled", self._sched_var.get())
        self._settings.set("scheduled_scan_folder", self._sched_folder.get())
        try:
            self._settings.set("scheduled_scan_interval_days", int(self._sched_interval.get()))
        except ValueError:
            pass
        # Restart scheduler
        self._scheduler.stop()
        self._scheduler.start()

    def _browse_sched(self):
        f = filedialog.askdirectory()
        if f:
            self._sched_folder.set(f)
            self._save_schedule()

    # Theme
    def _apply_theme(self, choice: str):
        ctk.set_appearance_mode(choice)
        self._settings.set("theme", choice.lower())
