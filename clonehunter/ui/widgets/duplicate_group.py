"""
Duplicate group widget: collapsible card containing file cards with group actions.
"""

from pathlib import Path
from typing import Callable, List, Optional, Set

import customtkinter as ctk

from .file_card import FileCard
from ...utils.file_utils import get_file_size_bytes, human_size


class DuplicateGroupWidget(ctk.CTkFrame):
    """Collapsible card for one group of duplicate files."""

    def __init__(
        self,
        master,
        group_index: int,
        file_paths: List[Path],
        match_type: str,
        similarity: Optional[float],
        on_selection_change: Callable,
        on_preview: Optional[Callable] = None,
        on_compare: Optional[Callable] = None,
        on_info: Optional[Callable] = None,
        **kwargs,
    ):
        super().__init__(master, corner_radius=10, border_width=1, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        self._file_paths = list(file_paths)
        self._match_type = match_type
        self._on_selection_change = on_selection_change
        self._on_preview = on_preview
        self._on_compare = on_compare
        self._on_info = on_info
        self._cards: List[FileCard] = []
        self._expanded = True

        # ── Header ───────────────────────────────────────────────────────
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=8, pady=(8, 0))
        header.grid_columnconfigure(1, weight=1)

        # Badge color
        if match_type == "exact":
            badge_fg = "#2ea44f"
            badge_text = "Exact Match"
        elif match_type == "near_image":
            badge_fg = "#d4a017"
            badge_text = f"Near Duplicate" + (f" ({similarity:.0f}%)" if similarity else "")
        else:
            badge_fg = "#d4a017"
            badge_text = f"Near Video Duplicate" + (f" ({similarity:.0f}%)" if similarity else "")

        type_icon = "🖼️" if "image" in match_type or match_type == "exact" else "🎬"

        ctk.CTkLabel(
            header, text=f" {badge_text} ",
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=badge_fg, corner_radius=6, text_color="white",
        ).grid(row=0, column=0, sticky="w")

        total_size = human_size(sum(get_file_size_bytes(p) for p in file_paths))
        ctk.CTkLabel(
            header,
            text=f"{type_icon}  {len(file_paths)} files  •  {total_size}",
            font=ctk.CTkFont(size=12), anchor="e",
        ).grid(row=0, column=1, sticky="e", padx=(8, 4))

        self._toggle_btn = ctk.CTkButton(
            header, text="▼", width=30, height=26,
            fg_color="transparent", border_width=1,
            command=self._toggle,
        )
        self._toggle_btn.grid(row=0, column=2, padx=(4, 0))

        # ── Content (file cards) ─────────────────────────────────────────
        self._content = ctk.CTkFrame(self, fg_color="transparent")
        self._content.grid(row=1, column=0, sticky="ew", padx=4, pady=4)
        self._build_cards()

        # ── Footer actions ───────────────────────────────────────────────
        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=8, pady=(0, 8))

        for text, cmd in [
            ("Keep All", self._keep_all),
            ("Keep First", self._keep_first),
            ("Keep Largest", self._keep_largest),
            ("Keep Newest", self._keep_newest),
        ]:
            ctk.CTkButton(
                footer, text=text, width=95, height=28,
                fg_color="transparent" if text == "Keep All" else "#b33a3a",
                hover_color="#555555" if text == "Keep All" else "#992d2d",
                border_width=1 if text == "Keep All" else 0,
                command=cmd,
            ).pack(side="left", padx=2)

    # ── Build ────────────────────────────────────────────────────────────

    def _build_cards(self):
        for w in self._content.winfo_children():
            w.destroy()
        self._cards.clear()

        show_cmp = len(self._file_paths) == 2

        for fp in self._file_paths:
            card = FileCard(
                self._content,
                file_path=fp,
                on_preview=self._on_preview,
                on_compare=self._on_compare if show_cmp else None,
                on_info=self._on_info,
                on_check_change=self._on_selection_change,
                show_compare=show_cmp,
            )
            card.pack(side="left", padx=4, pady=4, fill="y")
            self._cards.append(card)

    # ── Collapse / Expand ────────────────────────────────────────────────

    def _toggle(self):
        if self._expanded:
            self._content.grid_remove()
            self._toggle_btn.configure(text="▶")
        else:
            self._content.grid()
            self._toggle_btn.configure(text="▼")
        self._expanded = not self._expanded

    # ── Quick-select ─────────────────────────────────────────────────────

    def _keep_all(self):
        for c in self._cards:
            c.selected = False
        self._on_selection_change()

    def _keep_first(self):
        for i, c in enumerate(self._cards):
            c.selected = i != 0
        self._on_selection_change()

    def _keep_largest(self):
        if not self._cards:
            return
        largest = max(self._cards, key=lambda c: get_file_size_bytes(c.file_path))
        for c in self._cards:
            c.selected = c is not largest
        self._on_selection_change()

    def _keep_newest(self):
        if not self._cards:
            return
        def mtime(c):
            try:
                return c.file_path.stat().st_mtime
            except OSError:
                return 0
        newest = max(self._cards, key=mtime)
        for c in self._cards:
            c.selected = c is not newest
        self._on_selection_change()

    # ── Public API ───────────────────────────────────────────────────────

    def get_selected(self) -> Set[Path]:
        return {c.file_path for c in self._cards if c.selected}

    def remove_deleted(self, deleted: Set[Path]) -> int:
        for card in list(self._cards):
            if card.file_path in deleted:
                card.destroy()
                self._cards.remove(card)
                if card.file_path in self._file_paths:
                    self._file_paths.remove(card.file_path)
        return len(self._cards)
