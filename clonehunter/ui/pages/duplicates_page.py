"""
Duplicates Page — main duplicate results view with groups, actions, and export.
"""

import threading
from pathlib import Path
from tkinter import filedialog
from typing import List, Optional, Set

import customtkinter as ctk

from ..widgets.duplicate_group import DuplicateGroupWidget
from ..widgets.confirm_dialog import ConfirmDialog
from ..widgets.media_viewer import MediaViewer
from ..widgets.comparison_viewer import ComparisonViewer
from ..widgets.metadata_inspector import MetadataInspector
from ...core.scanner import ScanResult, DuplicateGroup
from ...core.report_exporter import export_csv, export_pdf
from ...utils.file_utils import (
    get_file_size_bytes, human_size, safe_delete, backup_file,
)
from ...utils.settings_manager import SettingsManager
from ...utils.history_manager import HistoryManager


class DuplicatesPage(ctk.CTkFrame):
    """Right-side content area for duplicate scan results."""

    def __init__(self, master, app_root, settings: SettingsManager, history: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        self._app = app_root
        self._settings = settings
        self._history = history
        self._groups: List[DuplicateGroupWidget] = []
        self._scan_result: Optional[ScanResult] = None
        self._dry_run = False

        # ── Header ───────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent", height=44)
        header.grid(row=0, column=0, sticky="ew", padx=12, pady=(10, 4))
        header.grid_columnconfigure(0, weight=1)

        self._count_label = ctk.CTkLabel(
            header, text="Run a scan to get started",
            font=ctk.CTkFont(size=14, weight="bold"), anchor="w",
        )
        self._count_label.grid(row=0, column=0, sticky="w")

        # Dry run banner
        self._dry_banner = ctk.CTkLabel(
            header, text="⚠  DRY RUN MODE — No files will be deleted",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#d4a017",
        )
        self._dry_banner.grid(row=1, column=0, columnspan=4, sticky="w", pady=(2, 0))
        self._dry_banner.grid_remove()

        self._select_all_var = ctk.BooleanVar(value=False)
        self._select_all_cb = ctk.CTkCheckBox(
            header, text="Select All", variable=self._select_all_var,
            command=self._toggle_select_all, width=100,
        )
        self._select_all_cb.grid(row=0, column=1, padx=(8, 4))
        self._select_all_cb.grid_remove()

        self._delete_btn = ctk.CTkButton(
            header, text="🗑  Delete Selected", width=160, height=32,
            fg_color="#b33a3a", hover_color="#992d2d",
            command=self._delete_selected,
        )
        self._delete_btn.grid(row=0, column=2, padx=4)
        self._delete_btn.grid_remove()

        self._export_btn = ctk.CTkButton(
            header, text="📤 Export", width=90, height=32,
            fg_color="transparent", border_width=1,
            command=self._export_menu,
        )
        self._export_btn.grid(row=0, column=3, padx=(4, 0))
        self._export_btn.grid_remove()

        # ── Scrollable results ───────────────────────────────────────────
        self._scroll = ctk.CTkScrollableFrame(self)
        self._scroll.grid(row=1, column=0, sticky="nsew", padx=8, pady=(0, 8))
        self._scroll.grid_columnconfigure(0, weight=1)

        self._empty = ctk.CTkLabel(
            self._scroll, text="📂  Run a scan to get started",
            font=ctk.CTkFont(size=16), text_color="gray",
        )
        self._empty.grid(row=0, column=0, pady=120)

    # ── Public API ───────────────────────────────────────────────────────

    def show_results(self, result: ScanResult, dry_run: bool = False):
        self._scan_result = result
        self._dry_run = dry_run

        for w in self._groups:
            w.destroy()
        self._groups.clear()
        self._empty.grid_remove()

        if dry_run:
            self._dry_banner.grid()
            self._delete_btn.configure(text="🗑  Simulate Delete")
        else:
            self._dry_banner.grid_remove()
            self._delete_btn.configure(text="🗑  Delete Selected")

        if not result.groups:
            self._empty.configure(text="✅  No duplicates found!")
            self._empty.grid()
            self._count_label.configure(text="No duplicates found")
            self._select_all_cb.grid_remove()
            self._delete_btn.grid_remove()
            self._export_btn.grid_remove()
            return

        self._count_label.configure(text=f"Duplicate Groups Found: {result.total_groups}")
        self._select_all_cb.grid()
        self._delete_btn.grid()
        self._export_btn.grid()

        for idx, group in enumerate(result.groups):
            w = DuplicateGroupWidget(
                self._scroll,
                group_index=idx,
                file_paths=list(group.file_paths),
                match_type=group.match_type,
                similarity=group.similarity,
                on_selection_change=self._update_count,
                on_preview=self._on_preview,
                on_compare=self._on_compare,
                on_info=self._on_info,
            )
            w.grid(row=idx, column=0, sticky="ew", pady=4)
            self._groups.append(w)

    # ── Callbacks ────────────────────────────────────────────────────────

    def _on_preview(self, path: Path):
        MediaViewer(self._app, path)

    def _on_compare(self, path: Path):
        # Find the group this path belongs to and open comparison with the other file
        for w in self._groups:
            if path in [c.file_path for c in w._cards] and len(w._cards) == 2:
                a, b = w._cards[0].file_path, w._cards[1].file_path
                ComparisonViewer(self._app, a, b)
                break

    def _on_info(self, path: Path):
        MetadataInspector(self._app, path)

    def _update_count(self):
        count = sum(len(w.get_selected()) for w in self._groups)
        label = "Simulate Delete" if self._dry_run else "Delete Selected"
        self._delete_btn.configure(text=f"🗑  {label} ({count})" if count else f"🗑  {label}")

    def _toggle_select_all(self):
        val = self._select_all_var.get()
        for w in self._groups:
            if val:
                w._keep_first()
            else:
                w._keep_all()
        self._update_count()

    # ── Delete ───────────────────────────────────────────────────────────

    def _delete_selected(self):
        all_selected: Set[Path] = set()
        for w in self._groups:
            all_selected.update(w.get_selected())
        if not all_selected:
            return

        total_size = sum(get_file_size_bytes(p) for p in all_selected)
        mode = self._settings.delete_mode
        mode_str = "Move to Trash" if mode == "trash" else "Permanently Delete"
        action = "Simulate deletion of" if self._dry_run else f"{mode_str}"

        dlg = ConfirmDialog(
            self._app,
            title="Confirm Deletion" if not self._dry_run else "Dry Run Preview",
            message=(
                f"{action} {len(all_selected)} file(s) ({human_size(total_size)})?\n\n"
                f"Mode: {mode_str}\n"
                f"Backup: {'Yes' if self._settings.backup_before_delete else 'No'}"
            ),
            confirm_text="Confirm" if not self._dry_run else "OK (No files deleted)",
        )
        if not dlg.get_result():
            return

        if self._dry_run:
            return  # show dialog only, no actual deletion

        errors: List[str] = []
        deleted: Set[Path] = set()
        backup_dir = Path(self._settings.backup_folder) if self._settings.backup_before_delete else None

        for fp in all_selected:
            # Backup first if enabled
            backup_path = ""
            if backup_dir:
                ok, bp = backup_file(fp, backup_dir)
                if ok:
                    backup_path = bp
                else:
                    errors.append(f"Backup failed for {fp.name}: {bp}")
                    continue

            ok, err = safe_delete(fp, mode)
            if ok:
                deleted.add(fp)
                self._history.record(
                    file_path=str(fp),
                    file_size=get_file_size_bytes(fp),
                    delete_mode=mode,
                    backup_path=backup_path,
                )
            else:
                errors.append(f"{fp.name}: {err}")

        # Update UI
        to_remove = []
        for w in self._groups:
            remaining = w.remove_deleted(deleted)
            if remaining <= 1:
                to_remove.append(w)
        for w in to_remove:
            w.destroy()
            self._groups.remove(w)

        if self._groups:
            self._count_label.configure(text=f"Duplicate Groups Found: {len(self._groups)}")
        else:
            self._count_label.configure(text="All duplicates resolved!")
            self._select_all_cb.grid_remove()
            self._delete_btn.grid_remove()
            self._empty.configure(text="✅  All duplicates resolved!")
            self._empty.grid()

        self._update_count()

        if errors:
            ConfirmDialog(
                self._app, title="Errors",
                message=f"{len(errors)} error(s):\n\n" + "\n".join(errors[:10]),
                confirm_text="OK", cancel_text="",
            )

    # ── Export ───────────────────────────────────────────────────────────

    def _export_menu(self):
        if not self._scan_result:
            return
        menu = ctk.CTkToplevel(self._app)
        menu.title("Export Results")
        menu.geometry("260x130")
        menu.transient(self._app)
        menu.grab_set()

        ctk.CTkButton(
            menu, text="Export as CSV", width=200, height=36,
            command=lambda: self._do_export("csv", menu),
        ).pack(pady=(16, 6))
        ctk.CTkButton(
            menu, text="Export as PDF", width=200, height=36,
            command=lambda: self._do_export("pdf", menu),
        ).pack(pady=6)

    def _do_export(self, fmt: str, menu):
        menu.grab_release()
        menu.destroy()
        ext = ".csv" if fmt == "csv" else ".pdf"
        path = filedialog.asksaveasfilename(
            defaultextension=ext,
            filetypes=[(f"{fmt.upper()} File", f"*{ext}")],
        )
        if not path:
            return
        sr = self._scan_result
        if fmt == "csv":
            export_csv(sr.groups, Path(path), sr.total_files_scanned)
        else:
            export_pdf(
                sr.groups, Path(path),
                folder_name=self._settings.get("last_scanned_folder", ""),
                total_scanned=sr.total_files_scanned,
                reclaimable=sr.space_recoverable,
            )
