"""
Top toolbar: app title, navigation tabs, and theme toggle.
"""

from typing import Callable, List

import customtkinter as ctk


class Toolbar(ctk.CTkFrame):
    """Full-width top bar with branding, navigation tabs, and theme toggle."""

    TAB_NAMES = ["Duplicates", "Quality", "Organizer", "Converter", "Analytics", "History", "Settings"]

    def __init__(self, master, on_tab_change: Callable[[str], None], **kwargs):
        super().__init__(master, height=52, corner_radius=0, **kwargs)
        self.grid_columnconfigure(1, weight=1)
        self._on_tab_change = on_tab_change
        self._active_tab = "Duplicates"
        self._tab_btns: dict[str, ctk.CTkButton] = {}

        # Logo / title
        ctk.CTkLabel(
            self, text="🔍 CloneHunter",
            font=ctk.CTkFont(size=20, weight="bold"), anchor="w",
        ).grid(row=0, column=0, padx=20, pady=10, sticky="w")

        # Navigation tabs
        nav = ctk.CTkFrame(self, fg_color="transparent")
        nav.grid(row=0, column=1, pady=8)

        for name in self.TAB_NAMES:
            btn = ctk.CTkButton(
                nav, text=name, width=90, height=32, corner_radius=8,
                fg_color="transparent", border_width=0,
                font=ctk.CTkFont(size=12),
                command=lambda n=name: self._select_tab(n),
            )
            btn.pack(side="left", padx=2)
            self._tab_btns[name] = btn

        self._highlight("Duplicates")

        # Theme toggle
        self._theme_btn = ctk.CTkButton(
            self, text="☀️ Light", width=90, height=32,
            corner_radius=8, fg_color="transparent", border_width=1,
            command=self._toggle_theme,
        )
        self._theme_btn.grid(row=0, column=2, padx=20, pady=10, sticky="e")

    def _select_tab(self, name: str):
        self._active_tab = name
        self._highlight(name)
        self._on_tab_change(name)

    def _highlight(self, active: str):
        for name, btn in self._tab_btns.items():
            if name == active:
                btn.configure(fg_color=("#3b8ed0", "#1f6aa5"), text_color="white")
            else:
                btn.configure(fg_color="transparent", text_color=("gray10", "gray90"))

    def _toggle_theme(self):
        current = ctk.get_appearance_mode()
        if current == "Dark":
            ctk.set_appearance_mode("Light")
            self._theme_btn.configure(text="🌙 Dark")
        else:
            ctk.set_appearance_mode("Dark")
            self._theme_btn.configure(text="☀️ Light")
