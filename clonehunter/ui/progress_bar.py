"""
Inline progress bar with step label for scan feedback.
"""

import customtkinter as ctk


class ProgressBar(ctk.CTkFrame):
    """Shows a determinate progress bar and a step label."""

    def __init__(self, master, **kwargs):
        super().__init__(master, **kwargs)
        self.grid_columnconfigure(0, weight=1)

        self._bar = ctk.CTkProgressBar(self, mode="determinate", height=14, corner_radius=6)
        self._bar.set(0)
        self._bar.grid(row=0, column=0, padx=10, pady=(8, 2), sticky="ew")

        self._label = ctk.CTkLabel(
            self, text="Waiting…", font=ctk.CTkFont(size=12), anchor="w",
        )
        self._label.grid(row=1, column=0, padx=10, pady=(0, 8), sticky="ew")

    def update_progress(self, step: str, current: int, total: int):
        if total > 0:
            self._bar.set(current / total)
            self._label.configure(text=f"{step}  ({current} / {total})")
        else:
            self._bar.set(0 if step != "Done" else 1.0)
            self._label.configure(text=step)

    def reset(self):
        self._bar.set(0)
        self._label.configure(text="Waiting…")
