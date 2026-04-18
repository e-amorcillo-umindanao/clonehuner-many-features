"""
Metadata inspector panel/popup showing EXIF and file metadata.
"""

from pathlib import Path

import customtkinter as ctk

from ...core.metadata_reader import read_metadata


class MetadataInspector(ctk.CTkToplevel):
    """Popup window showing detailed file metadata."""

    def __init__(self, master, file_path: Path, **kwargs):
        super().__init__(master, **kwargs)
        self.title(f"File Info — {file_path.name}")
        self.geometry("450x550")
        self.minsize(380, 400)
        self.transient(master)
        self.grab_set()

        meta = read_metadata(file_path)

        scroll = ctk.CTkScrollableFrame(self)
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        scroll.grid_columnconfigure(1, weight=1)

        row = 0

        # Section: File Info
        row = self._section(scroll, "File Information", row)

        basic_fields = [
            ("File Name", meta.get("file_name", "")),
            ("Full Path", meta.get("full_path", "")),
            ("File Size", meta.get("file_size", "")),
            ("File Type", meta.get("file_type", "")),
            ("Date Created", meta.get("date_created", "")),
            ("Date Modified", meta.get("date_modified", "")),
        ]
        for label, value in basic_fields:
            row = self._row(scroll, label, str(value), row)

        # Section: Media Info
        row = self._section(scroll, "Media Details", row)

        media_fields = [
            ("Resolution", meta.get("resolution", "N/A")),
            ("Color Mode", meta.get("color_mode", "")),
            ("DPI", meta.get("dpi", "")),
            ("Duration", meta.get("duration", "")),
            ("FPS", meta.get("fps", "")),
            ("Codec", meta.get("codec", "")),
        ]
        for label, value in media_fields:
            if value:
                row = self._row(scroll, label, str(value), row)

        # Section: EXIF
        exif = meta.get("exif", {})
        if exif:
            row = self._section(scroll, "EXIF Data", row)
            # Prioritize interesting EXIF tags
            priority = ["Make", "Model", "LensModel", "FNumber", "ExposureTime",
                        "ISOSpeedRatings", "DateTimeOriginal", "GPSInfo"]
            shown = set()
            for tag in priority:
                if tag in exif:
                    row = self._row(scroll, tag, str(exif[tag])[:100], row)
                    shown.add(tag)
            for tag, val in exif.items():
                if tag not in shown:
                    row = self._row(scroll, tag, str(val)[:100], row)

        # Close button
        ctk.CTkButton(
            self, text="Close", width=100, height=32,
            command=self._close,
        ).pack(pady=(0, 10))

        self.protocol("WM_DELETE_WINDOW", self._close)

    def _section(self, parent, title: str, row: int) -> int:
        ctk.CTkLabel(
            parent, text=title, font=ctk.CTkFont(size=13, weight="bold"),
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(12, 4))
        return row + 1

    def _row(self, parent, label: str, value: str, row: int) -> int:
        ctk.CTkLabel(
            parent, text=label, font=ctk.CTkFont(size=11, weight="bold"),
            text_color="gray", anchor="w",
        ).grid(row=row, column=0, sticky="w", padx=(8, 4), pady=1)
        ctk.CTkLabel(
            parent, text=value, font=ctk.CTkFont(size=11),
            anchor="w", wraplength=250,
        ).grid(row=row, column=1, sticky="w", padx=(0, 8), pady=1)
        return row + 1

    def _close(self):
        self.grab_release()
        self.destroy()
