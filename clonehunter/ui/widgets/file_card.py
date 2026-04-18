"""
Individual file card widget used inside duplicate groups and quality lists.
"""

from pathlib import Path
from typing import Callable, Optional

import customtkinter as ctk

from ...core.thumbnail import generate_thumbnail
from ...utils.file_utils import get_file_size_str, open_in_explorer


class FileCard(ctk.CTkFrame):
    """A vertical card showing thumbnail, file info, checkbox, and action buttons."""

    def __init__(
        self,
        master,
        file_path: Path,
        on_preview: Optional[Callable[[Path], None]] = None,
        on_compare: Optional[Callable[[Path], None]] = None,
        on_info: Optional[Callable[[Path], None]] = None,
        on_check_change: Optional[Callable[[], None]] = None,
        show_compare: bool = False,
        **kwargs,
    ):
        super().__init__(master, corner_radius=8, border_width=1, **kwargs)
        self.file_path = file_path
        self._on_check_change = on_check_change

        # Thumbnail
        try:
            thumb = generate_thumbnail(file_path)
            thumb_label = ctk.CTkLabel(self, image=thumb, text="")
            thumb_label.pack(padx=6, pady=(6, 2))
            self._thumb_ref = thumb  # prevent GC
        except Exception:
            ctk.CTkLabel(self, text="[no preview]", width=160, height=120).pack(padx=6, pady=(6, 2))

        # File name
        name = file_path.name
        display = (name[:22] + "…") if len(name) > 23 else name
        ctk.CTkLabel(self, text=display, font=ctk.CTkFont(size=12, weight="bold"), wraplength=150).pack(padx=6)

        # Size
        ctk.CTkLabel(self, text=get_file_size_str(file_path), font=ctk.CTkFont(size=11)).pack(padx=6)

        # Path (grayed)
        path_str = str(file_path.parent)
        display_path = (path_str[:28] + "…") if len(path_str) > 29 else path_str
        ctk.CTkLabel(self, text=display_path, font=ctk.CTkFont(size=10), text_color="gray", wraplength=150).pack(padx=6, pady=(0, 4))

        # Action buttons row
        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(padx=4, pady=2, fill="x")

        if on_preview:
            ctk.CTkButton(
                btn_row, text="👁", width=28, height=26,
                fg_color="transparent", border_width=1,
                command=lambda: on_preview(file_path),
            ).pack(side="left", padx=1)

        if show_compare and on_compare:
            ctk.CTkButton(
                btn_row, text="⚖", width=28, height=26,
                fg_color="transparent", border_width=1,
                command=lambda: on_compare(file_path),
            ).pack(side="left", padx=1)

        if on_info:
            ctk.CTkButton(
                btn_row, text="ℹ", width=28, height=26,
                fg_color="transparent", border_width=1,
                command=lambda: on_info(file_path),
            ).pack(side="left", padx=1)

        ctk.CTkButton(
            btn_row, text="📂", width=28, height=26,
            fg_color="transparent", border_width=1,
            command=lambda: open_in_explorer(file_path),
        ).pack(side="left", padx=1)

        # Checkbox at the bottom
        self.check_var = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(
            self, text="Delete", variable=self.check_var, width=70,
            command=self._on_check_change,
        ).pack(padx=6, pady=(2, 6))

    @property
    def selected(self) -> bool:
        return self.check_var.get()

    @selected.setter
    def selected(self, val: bool):
        self.check_var.set(val)
