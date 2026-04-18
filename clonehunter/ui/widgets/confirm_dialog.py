"""
Reusable confirmation dialog (CTkToplevel modal).
"""

import customtkinter as ctk
from typing import Optional


class ConfirmDialog(ctk.CTkToplevel):
    """Blocking modal confirmation dialog. Returns True/False via self.result."""

    def __init__(
        self,
        master,
        title: str = "Confirm",
        message: str = "Are you sure?",
        confirm_text: str = "Confirm",
        cancel_text: str = "Cancel",
        confirm_color: str = "#b33a3a",
        width: int = 420,
        height: int = 200,
    ):
        super().__init__(master)
        self.title(title)
        self.geometry(f"{width}x{height}")
        self.resizable(False, False)
        self.grab_set()
        self.transient(master)

        self.result: bool = False

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Message
        msg_label = ctk.CTkLabel(
            self, text=message, font=ctk.CTkFont(size=13),
            wraplength=width - 60, justify="center",
        )
        msg_label.grid(row=0, column=0, padx=20, pady=(24, 12), sticky="nsew")

        # Buttons
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.grid(row=1, column=0, pady=(0, 16))

        ctk.CTkButton(
            btn_frame, text=cancel_text, width=120, height=36,
            fg_color="transparent", border_width=1,
            command=self._cancel,
        ).pack(side="left", padx=8)

        ctk.CTkButton(
            btn_frame, text=confirm_text, width=120, height=36,
            fg_color=confirm_color, hover_color="#992d2d",
            command=self._confirm,
        ).pack(side="left", padx=8)

        # Center on parent
        self.update_idletasks()
        x = master.winfo_rootx() + (master.winfo_width() - width) // 2
        y = master.winfo_rooty() + (master.winfo_height() - height) // 2
        self.geometry(f"+{x}+{y}")

        self.protocol("WM_DELETE_WINDOW", self._cancel)

    def _confirm(self):
        self.result = True
        self.grab_release()
        self.destroy()

    def _cancel(self):
        self.result = False
        self.grab_release()
        self.destroy()

    def get_result(self) -> bool:
        """Block until the dialog is closed, then return the result."""
        self.wait_window()
        return self.result
