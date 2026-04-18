"""
Organizer Page — auto-sort by date, bulk rename, empty folder cleaner.
"""

import threading
from pathlib import Path
from tkinter import filedialog
from typing import List, Optional, Tuple

import customtkinter as ctk

from ..widgets.confirm_dialog import ConfirmDialog
from ...core.organizer import (
    plan_auto_sort, execute_auto_sort,
    find_empty_folders, delete_empty_folders,
    plan_bulk_rename, execute_bulk_rename,
)
from ...utils.constants import DATE_FOLDER_FORMATS, RENAME_TOKENS


class OrganizerPage(ctk.CTkFrame):
    """Organizer tools: auto-sort, bulk rename, and empty folder cleanup."""

    def __init__(self, master, app_root, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._tab_view = ctk.CTkTabview(self)
        self._tab_view.grid(row=0, column=0, sticky="nsew", padx=8, pady=8)

        self._build_sort_tab()
        self._build_rename_tab()
        self._build_empty_tab()

    # ── Auto-Sort Tab ────────────────────────────────────────────────────

    def _build_sort_tab(self):
        tab = self._tab_view.add("Sort by Date")
        tab.grid_columnconfigure(1, weight=1)

        row = 0
        ctk.CTkLabel(tab, text="Source Folder:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._sort_src = ctk.StringVar()
        ctk.CTkEntry(tab, textvariable=self._sort_src, state="disabled").grid(row=row, column=1, padx=4, pady=6, sticky="ew")
        ctk.CTkButton(tab, text="Browse", width=80, command=lambda: self._browse(self._sort_src)).grid(row=row, column=2, padx=8, pady=6)

        row += 1
        ctk.CTkLabel(tab, text="Destination:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._sort_dst = ctk.StringVar()
        ctk.CTkEntry(tab, textvariable=self._sort_dst, state="disabled").grid(row=row, column=1, padx=4, pady=6, sticky="ew")
        ctk.CTkButton(tab, text="Browse", width=80, command=lambda: self._browse(self._sort_dst)).grid(row=row, column=2, padx=8, pady=6)

        row += 1
        ctk.CTkLabel(tab, text="Format:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._sort_format = ctk.StringVar(value="YYYY/MM")
        ctk.CTkOptionMenu(tab, values=list(DATE_FOLDER_FORMATS.keys()), variable=self._sort_format).grid(row=row, column=1, padx=4, pady=6, sticky="w")

        row += 1
        ctk.CTkLabel(tab, text="No-date files:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._sort_unsorted = ctk.StringVar(value="unsorted")
        ctk.CTkOptionMenu(tab, values=["unsorted", "skip"], variable=self._sort_unsorted).grid(row=row, column=1, padx=4, pady=6, sticky="w")

        row += 1
        ctk.CTkButton(tab, text="Preview", width=100, command=self._preview_sort).grid(row=row, column=0, padx=8, pady=8)
        ctk.CTkButton(tab, text="Execute Sort", width=120, fg_color="#2ea44f", hover_color="#27883e", command=self._execute_sort).grid(row=row, column=1, padx=4, pady=8, sticky="w")

        row += 1
        self._sort_preview = ctk.CTkTextbox(tab, height=250, state="disabled")
        self._sort_preview.grid(row=row, column=0, columnspan=3, sticky="nsew", padx=8, pady=(0, 8))
        tab.grid_rowconfigure(row, weight=1)

        self._sort_plan: List[Tuple[Path, Path]] = []

    def _preview_sort(self):
        src, dst = self._sort_src.get(), self._sort_dst.get()
        if not src or not dst:
            return
        self._sort_plan = plan_auto_sort(
            Path(src), Path(dst),
            self._sort_format.get(), self._sort_unsorted.get(),
        )
        self._sort_preview.configure(state="normal")
        self._sort_preview.delete("1.0", "end")
        if not self._sort_plan:
            self._sort_preview.insert("end", "No files to sort.\n")
        else:
            for s, d in self._sort_plan[:200]:
                self._sort_preview.insert("end", f"{s.name}  →  {d.parent.name}/{d.name}\n")
            if len(self._sort_plan) > 200:
                self._sort_preview.insert("end", f"\n… and {len(self._sort_plan) - 200} more files")
        self._sort_preview.configure(state="disabled")

    def _execute_sort(self):
        if not self._sort_plan:
            return
        dlg = ConfirmDialog(self._app, message=f"Move {len(self._sort_plan)} file(s)?", confirm_color="#2ea44f")
        if not dlg.get_result():
            return
        errors = execute_auto_sort(self._sort_plan)
        self._sort_plan.clear()
        msg = f"Sort complete!" if not errors else f"Done with {len(errors)} error(s)"
        self._sort_preview.configure(state="normal")
        self._sort_preview.delete("1.0", "end")
        self._sort_preview.insert("end", msg + "\n")
        for e in errors:
            self._sort_preview.insert("end", f"  ✗ {e}\n")
        self._sort_preview.configure(state="disabled")

    # ── Bulk Rename Tab ──────────────────────────────────────────────────

    def _build_rename_tab(self):
        tab = self._tab_view.add("Bulk Rename")
        tab.grid_columnconfigure(1, weight=1)

        row = 0
        ctk.CTkLabel(tab, text="Folder:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._rename_folder = ctk.StringVar()
        ctk.CTkEntry(tab, textvariable=self._rename_folder, state="disabled").grid(row=row, column=1, padx=4, pady=6, sticky="ew")
        ctk.CTkButton(tab, text="Browse", width=80, command=lambda: self._browse(self._rename_folder)).grid(row=row, column=2, padx=8, pady=6)

        row += 1
        ctk.CTkLabel(tab, text="Pattern:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._rename_pattern = ctk.StringVar(value="{original}_{counter}")
        ctk.CTkEntry(tab, textvariable=self._rename_pattern).grid(row=row, column=1, padx=4, pady=6, sticky="ew")
        ctk.CTkLabel(tab, text="Tokens: " + ", ".join(RENAME_TOKENS), font=ctk.CTkFont(size=10), text_color="gray").grid(row=row+1, column=1, padx=4, sticky="w")
        row += 2

        opts_frame = ctk.CTkFrame(tab, fg_color="transparent")
        opts_frame.grid(row=row, column=0, columnspan=3, sticky="ew", padx=8, pady=4)

        ctk.CTkLabel(opts_frame, text="Sort by:").pack(side="left", padx=(0, 4))
        self._rename_sort = ctk.StringVar(value="name")
        ctk.CTkOptionMenu(opts_frame, values=["name", "date", "size"], variable=self._rename_sort, width=90).pack(side="left", padx=4)

        ctk.CTkLabel(opts_frame, text="Filter:").pack(side="left", padx=(12, 4))
        self._rename_filter = ctk.StringVar(value="all")
        ctk.CTkOptionMenu(opts_frame, values=["all", "images", "videos"], variable=self._rename_filter, width=90).pack(side="left", padx=4)

        ctk.CTkLabel(opts_frame, text="Padding:").pack(side="left", padx=(12, 4))
        self._rename_padding = ctk.IntVar(value=3)
        ctk.CTkEntry(opts_frame, textvariable=self._rename_padding, width=50).pack(side="left", padx=4)

        row += 1
        ctk.CTkButton(tab, text="Preview", width=100, command=self._preview_rename).grid(row=row, column=0, padx=8, pady=8)
        ctk.CTkButton(tab, text="Execute Rename", width=130, fg_color="#2ea44f", hover_color="#27883e", command=self._execute_rename).grid(row=row, column=1, padx=4, pady=8, sticky="w")

        row += 1
        self._rename_preview = ctk.CTkTextbox(tab, height=250, state="disabled")
        self._rename_preview.grid(row=row, column=0, columnspan=3, sticky="nsew", padx=8, pady=(0, 8))
        tab.grid_rowconfigure(row, weight=1)

        self._rename_plan: List[Tuple[Path, Path]] = []

    def _preview_rename(self):
        folder = self._rename_folder.get()
        if not folder:
            return
        self._rename_plan = plan_bulk_rename(
            Path(folder), self._rename_pattern.get(),
            sort_by=self._rename_sort.get(),
            counter_padding=self._rename_padding.get(),
            file_type_filter=self._rename_filter.get(),
        )
        self._rename_preview.configure(state="normal")
        self._rename_preview.delete("1.0", "end")
        if not self._rename_plan:
            self._rename_preview.insert("end", "No files to rename.\n")
        else:
            for old, new in self._rename_plan[:200]:
                self._rename_preview.insert("end", f"{old.name}  →  {new.name}\n")
        self._rename_preview.configure(state="disabled")

    def _execute_rename(self):
        if not self._rename_plan:
            return
        dlg = ConfirmDialog(self._app, message=f"Rename {len(self._rename_plan)} file(s)?", confirm_color="#2ea44f")
        if not dlg.get_result():
            return
        errors = execute_bulk_rename(self._rename_plan)
        self._rename_plan.clear()
        self._rename_preview.configure(state="normal")
        self._rename_preview.delete("1.0", "end")
        msg = "Rename complete!" if not errors else f"Done with {len(errors)} error(s)"
        self._rename_preview.insert("end", msg + "\n")
        for e in errors:
            self._rename_preview.insert("end", f"  ✗ {e}\n")
        self._rename_preview.configure(state="disabled")

    # ── Empty Folders Tab ────────────────────────────────────────────────

    def _build_empty_tab(self):
        tab = self._tab_view.add("Empty Folders")
        tab.grid_columnconfigure(1, weight=1)

        row = 0
        ctk.CTkLabel(tab, text="Folder:", font=ctk.CTkFont(size=12)).grid(row=row, column=0, padx=8, pady=6, sticky="w")
        self._empty_folder = ctk.StringVar()
        ctk.CTkEntry(tab, textvariable=self._empty_folder, state="disabled").grid(row=row, column=1, padx=4, pady=6, sticky="ew")
        ctk.CTkButton(tab, text="Browse", width=80, command=lambda: self._browse(self._empty_folder)).grid(row=row, column=2, padx=8, pady=6)

        row += 1
        ctk.CTkButton(tab, text="Find Empty Folders", width=160, command=self._find_empty).grid(row=row, column=0, padx=8, pady=8)
        ctk.CTkButton(tab, text="Delete Selected", width=130, fg_color="#b33a3a", hover_color="#992d2d", command=self._delete_empty).grid(row=row, column=1, padx=4, pady=8, sticky="w")

        row += 1
        self._empty_list = ctk.CTkTextbox(tab, height=250, state="disabled")
        self._empty_list.grid(row=row, column=0, columnspan=3, sticky="nsew", padx=8, pady=(0, 8))
        tab.grid_rowconfigure(row, weight=1)

        self._empty_dirs: List[Path] = []

    def _find_empty(self):
        folder = self._empty_folder.get()
        if not folder:
            return
        self._empty_dirs = find_empty_folders(Path(folder))
        self._empty_list.configure(state="normal")
        self._empty_list.delete("1.0", "end")
        if not self._empty_dirs:
            self._empty_list.insert("end", "No empty folders found.\n")
        else:
            for d in self._empty_dirs:
                self._empty_list.insert("end", f"  📁 {d}\n")
            self._empty_list.insert("end", f"\n{len(self._empty_dirs)} empty folder(s) found.")
        self._empty_list.configure(state="disabled")

    def _delete_empty(self):
        if not self._empty_dirs:
            return
        dlg = ConfirmDialog(self._app, message=f"Delete {len(self._empty_dirs)} empty folder(s)?")
        if not dlg.get_result():
            return
        errors = delete_empty_folders(self._empty_dirs)
        self._empty_dirs.clear()
        self._empty_list.configure(state="normal")
        self._empty_list.delete("1.0", "end")
        msg = "Cleanup complete!" if not errors else f"Done with {len(errors)} error(s)"
        self._empty_list.insert("end", msg + "\n")
        for e in errors:
            self._empty_list.insert("end", f"  ✗ {e}\n")
        self._empty_list.configure(state="disabled")

    # ── Helpers ───────────────────────────────────────────────────────────

    def _browse(self, var: ctk.StringVar):
        f = filedialog.askdirectory()
        if f:
            var.set(f)
