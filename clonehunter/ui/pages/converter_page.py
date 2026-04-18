"""
Converter Page — batch HEIC/HEIF to JPG/PNG conversion with live preview.
"""

import threading
from pathlib import Path
from tkinter import filedialog
from typing import List, Optional

import customtkinter as ctk

from ..widgets.confirm_dialog import ConfirmDialog
from ...core.heic_converter import (
    find_heic_files, convert_batch, ConversionSummary,
)
from ...core.thumbnail import generate_thumbnail
from ...utils.file_utils import get_file_size_str, human_size, open_in_explorer
from ...utils.settings_manager import SettingsManager
from ...utils.history_manager import HistoryManager


class ConverterPage(ctk.CTkFrame):
    """HEIC/HEIF batch converter UI page."""

    def __init__(self, master, app_root, settings: SettingsManager,
                 history: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self._settings = settings
        self._history = history
        self._heic_files: List[Path] = []
        self._convert_thread: Optional[threading.Thread] = None
        self._cancel_event = threading.Event()

        self.grid_columnconfigure(0, weight=0)  # options panel
        self.grid_columnconfigure(1, weight=1)  # results panel
        self.grid_rowconfigure(0, weight=1)

        self._build_options_panel()
        self._build_results_panel()

    # ══════════════════════════════════════════════════════════════════════
    # Options Panel (left side)
    # ══════════════════════════════════════════════════════════════════════

    def _build_options_panel(self):
        panel = ctk.CTkScrollableFrame(self, width=300)
        panel.grid(row=0, column=0, sticky="ns", padx=(8, 4), pady=8)
        panel.grid_columnconfigure(0, weight=1)

        row = 0

        # ── Source ───────────────────────────────────────────────────────
        ctk.CTkLabel(panel, text="Source", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=row, column=0, sticky="w", padx=8, pady=(12, 4))
        row += 1

        self._src_var = ctk.StringVar()
        ctk.CTkEntry(panel, textvariable=self._src_var, state="disabled").grid(
            row=row, column=0, sticky="ew", padx=8, pady=2)
        row += 1
        ctk.CTkButton(panel, text="Browse…", height=30, command=self._browse_src).grid(
            row=row, column=0, sticky="ew", padx=8, pady=2)
        row += 1

        self._subfolders_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(panel, text="Include subfolders", variable=self._subfolders_var,
                        command=self._refresh_file_list).grid(
            row=row, column=0, sticky="w", padx=12, pady=4)
        row += 1

        self._count_label = ctk.CTkLabel(panel, text="No folder selected",
                                          font=ctk.CTkFont(size=12), text_color="gray")
        self._count_label.grid(row=row, column=0, sticky="w", padx=12, pady=(0, 8))
        row += 1

        # ── Output ───────────────────────────────────────────────────────
        ctk.CTkLabel(panel, text="Output", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=row, column=0, sticky="w", padx=8, pady=(12, 4))
        row += 1

        self._output_mode = ctk.StringVar(value="same")
        ctk.CTkRadioButton(panel, text="Same folder as source",
                           variable=self._output_mode, value="same").grid(
            row=row, column=0, sticky="w", padx=16, pady=2)
        row += 1
        ctk.CTkRadioButton(panel, text="Custom folder",
                           variable=self._output_mode, value="custom").grid(
            row=row, column=0, sticky="w", padx=16, pady=2)
        row += 1

        self._dst_var = ctk.StringVar()
        self._dst_entry = ctk.CTkEntry(panel, textvariable=self._dst_var, state="disabled")
        self._dst_entry.grid(row=row, column=0, sticky="ew", padx=8, pady=2)
        row += 1
        ctk.CTkButton(panel, text="Browse…", height=28, width=80,
                      command=self._browse_dst).grid(
            row=row, column=0, sticky="w", padx=8, pady=2)
        row += 1

        self._mirror_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(panel, text="Mirror folder structure", variable=self._mirror_var).grid(
            row=row, column=0, sticky="w", padx=16, pady=4)
        row += 1

        # ── Format ───────────────────────────────────────────────────────
        ctk.CTkLabel(panel, text="Format", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=row, column=0, sticky="w", padx=8, pady=(12, 4))
        row += 1

        self._format_var = ctk.StringVar(value="JPEG")
        ctk.CTkOptionMenu(panel, values=["JPEG", "PNG"], variable=self._format_var,
                          command=self._on_format_change).grid(
            row=row, column=0, sticky="ew", padx=8, pady=2)
        row += 1

        qual_frame = ctk.CTkFrame(panel, fg_color="transparent")
        qual_frame.grid(row=row, column=0, sticky="ew", padx=8, pady=4)
        qual_frame.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(qual_frame, text="Quality:", font=ctk.CTkFont(size=12)).grid(
            row=0, column=0, padx=(0, 8))
        self._quality_var = ctk.IntVar(value=90)
        self._quality_slider = ctk.CTkSlider(qual_frame, from_=50, to=100,
                                              variable=self._quality_var, number_of_steps=50)
        self._quality_slider.grid(row=0, column=1, sticky="ew")
        self._quality_label = ctk.CTkLabel(qual_frame, text="90", width=30, font=ctk.CTkFont(size=12))
        self._quality_label.grid(row=0, column=2, padx=(4, 0))
        self._quality_var.trace_add("write", lambda *_: self._quality_label.configure(
            text=str(self._quality_var.get())))
        self._quality_frame = qual_frame
        row += 1

        # ── Options ──────────────────────────────────────────────────────
        ctk.CTkLabel(panel, text="Options", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=row, column=0, sticky="w", padx=8, pady=(12, 4))
        row += 1

        self._exif_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(panel, text="Preserve EXIF metadata", variable=self._exif_var).grid(
            row=row, column=0, sticky="w", padx=16, pady=2)
        row += 1

        self._delete_orig_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(panel, text="Delete original after conversion",
                        variable=self._delete_orig_var).grid(
            row=row, column=0, sticky="w", padx=16, pady=2)
        row += 1

        self._skip_existing_var = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(panel, text="Skip if converted exists", variable=self._skip_existing_var).grid(
            row=row, column=0, sticky="w", padx=16, pady=(2, 8))
        row += 1

        # ── Naming ───────────────────────────────────────────────────────
        ctk.CTkLabel(panel, text="Naming", font=ctk.CTkFont(size=14, weight="bold")).grid(
            row=row, column=0, sticky="w", padx=8, pady=(12, 4))
        row += 1

        self._naming_mode = ctk.StringVar(value="keep")
        ctk.CTkOptionMenu(panel, values=["keep", "suffix", "pattern"],
                          variable=self._naming_mode,
                          command=lambda _: self._toggle_naming()).grid(
            row=row, column=0, sticky="ew", padx=8, pady=2)
        row += 1

        self._naming_value = ctk.StringVar(value="_converted")
        self._naming_entry = ctk.CTkEntry(panel, textvariable=self._naming_value,
                                           placeholder_text="suffix or pattern")
        self._naming_entry.grid(row=row, column=0, sticky="ew", padx=8, pady=2)
        self._naming_entry.grid_remove()
        row += 1

        # ── Convert Button ───────────────────────────────────────────────
        self._convert_btn = ctk.CTkButton(
            panel, text="▶  Start Conversion", height=42,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color="#2ea44f", hover_color="#27883e",
            command=self._toggle_convert,
        )
        self._convert_btn.grid(row=row, column=0, sticky="ew", padx=8, pady=(16, 8))
        row += 1

        # ── Progress ─────────────────────────────────────────────────────
        self._progress_bar = ctk.CTkProgressBar(panel, mode="determinate", height=14)
        self._progress_bar.set(0)
        self._progress_bar.grid(row=row, column=0, sticky="ew", padx=8, pady=2)
        self._progress_bar.grid_remove()
        row += 1
        self._progress_label = ctk.CTkLabel(panel, text="", font=ctk.CTkFont(size=11))
        self._progress_label.grid(row=row, column=0, sticky="w", padx=8, pady=(0, 8))
        self._progress_label.grid_remove()

    # ══════════════════════════════════════════════════════════════════════
    # Results Panel (right side)
    # ══════════════════════════════════════════════════════════════════════

    def _build_results_panel(self):
        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(4, 8), pady=8)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        # Header
        self._result_header = ctk.CTkLabel(
            right, text="HEIC/HEIF Converter",
            font=ctk.CTkFont(size=15, weight="bold"), anchor="w",
        )
        self._result_header.grid(row=0, column=0, sticky="w", padx=8, pady=(8, 4))

        # Summary banner (hidden until conversion done)
        self._summary_banner = ctk.CTkFrame(right, corner_radius=8, border_width=1)
        self._summary_banner.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 4))
        self._summary_banner.grid_remove()
        self._summary_banner.grid_columnconfigure(0, weight=1)
        self._summary_text = ctk.CTkLabel(self._summary_banner, text="",
                                           font=ctk.CTkFont(size=12), anchor="w", justify="left")
        self._summary_text.grid(row=0, column=0, padx=12, pady=8, sticky="w")
        self._open_output_btn = ctk.CTkButton(
            self._summary_banner, text="📂 Open Output", width=130, height=30,
            command=self._open_output,
        )
        self._open_output_btn.grid(row=0, column=1, padx=8, pady=8)

        # Scrollable file table
        self._table = ctk.CTkScrollableFrame(right)
        self._table.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))
        self._table.grid_columnconfigure(1, weight=1)

        # Empty state
        self._empty = ctk.CTkLabel(
            self._table, text="📂  Select a source folder to find HEIC files",
            font=ctk.CTkFont(size=14), text_color="gray",
        )
        self._empty.grid(row=0, column=0, columnspan=5, pady=100)

        self._status_labels = {}

    # ══════════════════════════════════════════════════════════════════════
    # Actions
    # ══════════════════════════════════════════════════════════════════════

    def _browse_src(self):
        f = filedialog.askdirectory()
        if f:
            self._src_var.set(f)
            self._refresh_file_list()

    def _browse_dst(self):
        f = filedialog.askdirectory()
        if f:
            self._dst_var.set(f)

    def _on_format_change(self, fmt: str):
        if fmt == "PNG":
            self._quality_frame.grid_remove()
        else:
            self._quality_frame.grid()

    def _toggle_naming(self):
        if self._naming_mode.get() in ("suffix", "pattern"):
            self._naming_entry.grid()
        else:
            self._naming_entry.grid_remove()

    def _refresh_file_list(self):
        src = self._src_var.get()
        if not src:
            return

        self._heic_files = find_heic_files(Path(src), self._subfolders_var.get())
        self._count_label.configure(
            text=f"{len(self._heic_files)} HEIC file(s) found",
            text_color="white" if self._heic_files else "gray",
        )
        self._build_table()

    def _build_table(self):
        for w in self._table.winfo_children():
            w.destroy()
        self._status_labels.clear()
        self._summary_banner.grid_remove()

        if not self._heic_files:
            self._empty = ctk.CTkLabel(
                self._table, text="No HEIC/HEIF files found in this folder",
                font=ctk.CTkFont(size=14), text_color="gray",
            )
            self._empty.grid(row=0, column=0, columnspan=5, pady=100)
            return

        # Header row
        headers = ["#", "File Name", "Size", "Output Name", "Status"]
        for col, h in enumerate(headers):
            ctk.CTkLabel(
                self._table, text=h, font=ctk.CTkFont(size=11, weight="bold"),
                text_color="gray",
            ).grid(row=0, column=col, padx=6, pady=4, sticky="w")

        target_ext = ".jpg" if self._format_var.get() == "JPEG" else ".png"

        for idx, fp in enumerate(self._heic_files[:500], start=1):
            out_name = f"{fp.stem}{target_ext}"
            if self._naming_mode.get() == "suffix":
                out_name = f"{fp.stem}{self._naming_value.get()}{target_ext}"

            ctk.CTkLabel(self._table, text=str(idx), font=ctk.CTkFont(size=11), width=30).grid(
                row=idx, column=0, padx=6, pady=2, sticky="w")

            name_display = fp.name[:35] + "…" if len(fp.name) > 35 else fp.name
            ctk.CTkLabel(self._table, text=name_display, font=ctk.CTkFont(size=11)).grid(
                row=idx, column=1, padx=6, pady=2, sticky="w")

            ctk.CTkLabel(self._table, text=get_file_size_str(fp), font=ctk.CTkFont(size=11)).grid(
                row=idx, column=2, padx=6, pady=2, sticky="w")

            ctk.CTkLabel(self._table, text=out_name, font=ctk.CTkFont(size=11), text_color="gray").grid(
                row=idx, column=3, padx=6, pady=2, sticky="w")

            status = ctk.CTkLabel(self._table, text="Pending", font=ctk.CTkFont(size=11),
                                   text_color="#d4a017")
            status.grid(row=idx, column=4, padx=6, pady=2, sticky="w")
            self._status_labels[fp] = status

        if len(self._heic_files) > 500:
            ctk.CTkLabel(
                self._table, text=f"… and {len(self._heic_files) - 500} more files",
                font=ctk.CTkFont(size=11), text_color="gray",
            ).grid(row=501, column=0, columnspan=5, pady=8)

    # ── Conversion ───────────────────────────────────────────────────────

    def _toggle_convert(self):
        if self._convert_thread and self._convert_thread.is_alive():
            self._cancel_event.set()
            self._convert_btn.configure(text="Cancelling…", state="disabled")
        else:
            self._start_convert()

    def _start_convert(self):
        if not self._heic_files:
            return

        self._cancel_event.clear()
        self._convert_btn.configure(text="⏹  Cancel", fg_color="#b33a3a", hover_color="#992d2d")
        self._progress_bar.set(0)
        self._progress_bar.grid()
        self._progress_label.grid()
        self._summary_banner.grid_remove()

        src_root = Path(self._src_var.get())
        output_folder = Path(self._dst_var.get()) if self._output_mode.get() == "custom" and self._dst_var.get() else None

        def _progress(cur, total, name):
            self._app.after(0, self._update_progress, cur, total, name)

        def _worker():
            summary = convert_batch(
                files=self._heic_files,
                source_root=src_root,
                output_folder=output_folder,
                target_format=self._format_var.get(),
                quality=self._quality_var.get(),
                preserve_exif=self._exif_var.get(),
                delete_original=self._delete_orig_var.get(),
                skip_existing=self._skip_existing_var.get(),
                naming_mode=self._naming_mode.get(),
                naming_value=self._naming_value.get(),
                mirror_structure=self._mirror_var.get(),
                progress_callback=_progress,
                cancel_event=self._cancel_event,
            )
            self._app.after(0, self._convert_finished, summary)

        self._convert_thread = threading.Thread(target=_worker, daemon=True)
        self._convert_thread.start()

    def _update_progress(self, cur: int, total: int, name: str):
        self._progress_bar.set(cur / total if total else 0)
        self._progress_label.configure(text=f"Converting {cur} of {total}: {name}")

        # Update status labels
        if cur <= len(self._heic_files):
            fp = self._heic_files[cur - 1]
            if fp in self._status_labels:
                self._status_labels[fp].configure(text="Converting…", text_color="#4a90d9")

    def _convert_finished(self, summary: ConversionSummary):
        self._convert_btn.configure(
            text="▶  Start Conversion", state="normal",
            fg_color="#2ea44f", hover_color="#27883e",
        )
        self._progress_bar.grid_remove()
        self._progress_label.grid_remove()

        # Update individual statuses
        for result in summary.results:
            if result.source in self._status_labels:
                lbl = self._status_labels[result.source]
                if result.success:
                    lbl.configure(text="Done ✓", text_color="#2ea44f")
                else:
                    lbl.configure(text=f"Failed ✗", text_color="#d94a4a")

        # Show summary banner
        self._summary_text.configure(
            text=(
                f"{summary.succeeded} file(s) converted successfully.  "
                f"{summary.failed} failed.  "
                f"Space difference: {human_size(summary.space_saved)}"
            )
        )
        self._summary_banner.grid()

    def _open_output(self):
        dst = self._dst_var.get()
        if dst and Path(dst).exists():
            open_in_explorer(Path(dst))
        elif self._src_var.get():
            open_in_explorer(Path(self._src_var.get()))
