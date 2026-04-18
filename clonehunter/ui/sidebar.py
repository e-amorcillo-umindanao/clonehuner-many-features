"""
Left sidebar: folder picker, multi-folder list, scan settings, scan button,
progress bar, and scan summary.
"""

import threading
from pathlib import Path
from tkinter import filedialog
from typing import Callable, List, Optional

import customtkinter as ctk

from .progress_bar import ProgressBar
from ..utils.file_utils import human_size
from ..utils.settings_manager import SettingsManager
from ..core.scanner import run_scan, ScanResult


class Sidebar(ctk.CTkFrame):
    """Left-column controls for selecting folders and launching scans."""

    def __init__(
        self,
        master,
        app_root: ctk.CTk,
        settings: SettingsManager,
        on_scan_complete: Callable[[ScanResult, bool], None],
        **kwargs,
    ):
        super().__init__(master, width=280, corner_radius=0, **kwargs)
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)

        self._app = app_root
        self._settings = settings
        self._on_scan_complete = on_scan_complete
        self._scan_thread: Optional[threading.Thread] = None
        self._cancel_event = threading.Event()
        self._folders: List[str] = []

        row = 0

        # ── Folder selector ──────────────────────────────────────────────
        ctk.CTkLabel(self, text="Scan Folders", font=ctk.CTkFont(size=14, weight="bold")).grid(row=row, column=0, padx=16, pady=(20, 4), sticky="w")
        row += 1

        self._folder_list = ctk.CTkTextbox(self, height=70, state="disabled")
        self._folder_list.grid(row=row, column=0, padx=16, pady=(0, 4), sticky="ew")
        row += 1

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.grid(row=row, column=0, padx=16, pady=(0, 12), sticky="ew")
        ctk.CTkButton(btn_row, text="+ Add Folder", height=30, command=self._add_folder).pack(side="left", expand=True, fill="x", padx=(0, 4))
        ctk.CTkButton(btn_row, text="Clear", height=30, width=60, fg_color="transparent", border_width=1, command=self._clear_folders).pack(side="right")
        row += 1

        # Load last folder
        last = settings.get("last_scanned_folder", "")
        if last:
            self._folders.append(last)
            self._refresh_folder_list()

        # ── Scan settings ────────────────────────────────────────────────
        ctk.CTkLabel(self, text="Scan Settings", font=ctk.CTkFont(size=14, weight="bold")).grid(row=row, column=0, padx=16, pady=(8, 4), sticky="w")
        row += 1

        self._incl_images = ctk.BooleanVar(value=settings.get("scan_include_images", True))
        ctk.CTkCheckBox(self, text="Include Images", variable=self._incl_images).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1

        self._incl_videos = ctk.BooleanVar(value=settings.get("scan_include_videos", True))
        ctk.CTkCheckBox(self, text="Include Videos", variable=self._incl_videos).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1

        self._near_dupes = ctk.BooleanVar(value=settings.get("scan_near_duplicates", True))
        ctk.CTkCheckBox(self, text="Find Near-Duplicates", variable=self._near_dupes).grid(row=row, column=0, padx=24, pady=4, sticky="w")
        row += 1

        self._dry_run = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self, text="Dry Run Mode", variable=self._dry_run).grid(row=row, column=0, padx=24, pady=(4, 12), sticky="w")
        row += 1

        self._quality_check = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(self, text="Run Quality Analysis", variable=self._quality_check).grid(row=row, column=0, padx=24, pady=(0, 12), sticky="w")
        row += 1

        # ── Scan / Cancel button ─────────────────────────────────────────
        self._scan_btn = ctk.CTkButton(
            self, text="▶  Start Scan", height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            command=self._toggle_scan,
        )
        self._scan_btn.grid(row=row, column=0, padx=16, pady=(0, 8), sticky="ew")
        row += 1

        # ── Progress bar ─────────────────────────────────────────────────
        self._progress = ProgressBar(self)
        self._progress.grid(row=row, column=0, padx=16, pady=(0, 8), sticky="ew")
        self._progress.grid_remove()
        row += 1

        # ── Summary ─────────────────────────────────────────────────────
        self._summary_frame = ctk.CTkFrame(self, fg_color="transparent")
        self._summary_frame.grid(row=row, column=0, padx=16, pady=(8, 16), sticky="ew")
        self._summary_frame.grid_remove()
        self._summary_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(self._summary_frame, text="Scan Complete", font=ctk.CTkFont(size=13, weight="bold"), anchor="w").grid(row=0, column=0, sticky="w")
        self._summary_text = ctk.CTkLabel(self._summary_frame, text="", font=ctk.CTkFont(size=12), anchor="w", justify="left")
        self._summary_text.grid(row=1, column=0, sticky="w", pady=(4, 0))

        # ── Undo button (persistent) ─────────────────────────────────────
        row += 1
        self._undo_btn = ctk.CTkButton(
            self, text="↩ Undo Last Delete", height=32,
            fg_color="transparent", border_width=1,
            command=self._undo_last,
            state="disabled",
        )
        self._undo_btn.grid(row=row, column=0, padx=16, pady=(4, 12), sticky="ew")

    # ── Folder management ────────────────────────────────────────────────

    def _add_folder(self):
        f = filedialog.askdirectory()
        if f and f not in self._folders:
            self._folders.append(f)
            self._refresh_folder_list()

    def _clear_folders(self):
        self._folders.clear()
        self._refresh_folder_list()

    def _refresh_folder_list(self):
        self._folder_list.configure(state="normal")
        self._folder_list.delete("1.0", "end")
        for f in self._folders:
            self._folder_list.insert("end", f + "\n")
        self._folder_list.configure(state="disabled")

    # ── Scan lifecycle ───────────────────────────────────────────────────

    def _toggle_scan(self):
        if self._scan_thread and self._scan_thread.is_alive():
            # Cancel
            self._cancel_event.set()
            self._scan_btn.configure(text="Cancelling…", state="disabled")
        else:
            self._start_scan()

    def _start_scan(self):
        if not self._folders:
            return

        # Persist last folder
        self._settings.set("last_scanned_folder", self._folders[0])
        self._settings.set("scan_include_images", self._incl_images.get())
        self._settings.set("scan_include_videos", self._incl_videos.get())
        self._settings.set("scan_near_duplicates", self._near_dupes.get())

        self._cancel_event.clear()
        self._scan_btn.configure(text="⏹  Cancel Scan", fg_color="#b33a3a", hover_color="#992d2d")
        self._progress.reset()
        self._progress.grid()
        self._summary_frame.grid_remove()

        def _cb(step, cur, tot):
            self._app.after(0, self._progress.update_progress, step, cur, tot)

        def _worker():
            result = run_scan(
                folders=[Path(f) for f in self._folders],
                settings=self._settings,
                include_images=self._incl_images.get(),
                include_videos=self._incl_videos.get(),
                near_duplicates=self._near_dupes.get(),
                run_quality=self._quality_check.get(),
                progress_callback=_cb,
                cancel_event=self._cancel_event,
            )
            self._app.after(0, self._scan_finished, result)

        self._scan_thread = threading.Thread(target=_worker, daemon=True)
        self._scan_thread.start()

    def _scan_finished(self, result: ScanResult):
        self._scan_btn.configure(
            text="▶  Start Scan", state="normal",
            fg_color=("#3b8ed0", "#1f6aa5"), hover_color=("#36719f", "#144870"),
        )
        self._progress.grid_remove()

        self._summary_text.configure(
            text=(
                f"Files scanned: {result.total_files_scanned}\n"
                f"Duplicate groups: {result.total_groups}\n"
                f"Recoverable: {human_size(result.space_recoverable)}"
            )
        )
        self._summary_frame.grid()

        self._on_scan_complete(result, self._dry_run.get())

    # ── Undo ─────────────────────────────────────────────────────────────

    def enable_undo(self):
        self._undo_btn.configure(state="normal")

    def _undo_last(self):
        # Delegate to app
        self._app.undo_last_delete()
