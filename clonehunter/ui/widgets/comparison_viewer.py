"""
Side-by-side file comparison modal.
"""

from pathlib import Path

import customtkinter as ctk
from PIL import Image

from ...core.metadata_reader import read_metadata
from ...core.thumbnail import generate_thumbnail
from ...utils.file_utils import get_file_size_str, human_size, get_file_size_bytes


class ComparisonViewer(ctk.CTkToplevel):
    """Wide modal showing two files side by side with action buttons."""

    def __init__(self, master, file_a: Path, file_b: Path, on_delete=None, **kwargs):
        super().__init__(master, **kwargs)
        self.title(f"Compare: {file_a.name}  vs  {file_b.name}")
        self.geometry("1000x600")
        self.minsize(800, 500)
        self.transient(master)
        self.grab_set()

        self._file_a = file_a
        self._file_b = file_b
        self._on_delete = on_delete
        self.result = None  # "left" | "right" | None

        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=0)
        self.grid_columnconfigure(2, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Left panel
        self._build_panel(file_a, 0)

        # Center divider
        ctk.CTkLabel(self, text="↔", font=ctk.CTkFont(size=24), width=30).grid(
            row=0, column=1, padx=4
        )

        # Right panel
        self._build_panel(file_b, 2)

        # Action buttons
        btn_bar = ctk.CTkFrame(self, fg_color="transparent")
        btn_bar.grid(row=1, column=0, columnspan=3, pady=12)

        ctk.CTkButton(
            btn_bar, text="Keep Left, Delete Right", width=200, height=36,
            fg_color="#b33a3a", hover_color="#992d2d",
            command=lambda: self._choose("right"),
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_bar, text="Keep Both", width=120, height=36,
            fg_color="transparent", border_width=1,
            command=self._keep_both,
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_bar, text="Keep Right, Delete Left", width=200, height=36,
            fg_color="#b33a3a", hover_color="#992d2d",
            command=lambda: self._choose("left"),
        ).pack(side="left", padx=8)

        self.protocol("WM_DELETE_WINDOW", self._close)

    def _build_panel(self, fpath: Path, col: int):
        panel = ctk.CTkFrame(self)
        panel.grid(row=0, column=col, sticky="nsew", padx=8, pady=8)
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        # Image
        try:
            pil = Image.open(fpath).copy()
            pil.thumbnail((440, 400), Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
            img_label = ctk.CTkLabel(panel, image=ctk_img, text="")
            img_label.grid(row=0, column=0, padx=8, pady=8)
            # prevent GC
            setattr(panel, "_img_ref", ctk_img)
        except Exception:
            ctk.CTkLabel(panel, text="[Cannot preview]").grid(row=0, column=0, padx=8, pady=8)

        # Metadata
        meta = read_metadata(fpath)
        info_text = (
            f"Name: {fpath.name}\n"
            f"Size: {get_file_size_str(fpath)}\n"
            f"Resolution: {meta.get('resolution', 'N/A')}\n"
            f"Modified: {meta.get('date_modified', 'N/A')}"
        )
        ctk.CTkLabel(
            panel, text=info_text, font=ctk.CTkFont(size=11),
            justify="left", anchor="w",
        ).grid(row=1, column=0, padx=12, pady=(0, 8), sticky="w")

    def _choose(self, delete_side: str):
        self.result = delete_side
        if self._on_delete:
            target = self._file_a if delete_side == "left" else self._file_b
            self._on_delete(target)
        self._close()

    def _keep_both(self):
        self.result = None
        self._close()

    def _close(self):
        self.grab_release()
        self.destroy()
