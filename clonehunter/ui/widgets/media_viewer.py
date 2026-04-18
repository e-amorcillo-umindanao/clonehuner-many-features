"""
Full-screen media viewer modal.
Images: display with zoom/pan.
Videos: frame-by-frame playback with seek slider.
"""

import threading
import time
from pathlib import Path
from typing import Optional

import cv2
import customtkinter as ctk
from PIL import Image, ImageTk

from ...utils.file_utils import is_video, open_file_default, get_file_size_str
from ...core.metadata_reader import read_metadata


class MediaViewer(ctk.CTkToplevel):
    """Modal window for previewing an image or video file."""

    def __init__(self, master, file_path: Path, **kwargs):
        super().__init__(master, **kwargs)
        self.file_path = file_path
        self._playing = False
        self._stop_event = threading.Event()
        self._cap: Optional[cv2.VideoCapture] = None

        meta = read_metadata(file_path)
        res = meta.get("resolution", "")
        size = get_file_size_str(file_path)
        self.title(f"{file_path.name}  —  {res}  •  {size}")
        self.geometry("900x650")
        self.minsize(600, 400)
        self.transient(master)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Canvas area
        self._image_label = ctk.CTkLabel(self, text="Loading…")
        self._image_label.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)

        # Controls bar
        controls = ctk.CTkFrame(self, fg_color="transparent", height=50)
        controls.grid(row=1, column=0, sticky="ew", padx=10, pady=(0, 10))
        controls.grid_columnconfigure(1, weight=1)

        if is_video(file_path):
            self._play_btn = ctk.CTkButton(
                controls, text="▶ Play", width=80, height=32, command=self._toggle_play,
            )
            self._play_btn.grid(row=0, column=0, padx=(0, 8))

            self._seek_var = ctk.DoubleVar(value=0)
            self._seek_slider = ctk.CTkSlider(
                controls, from_=0, to=100, variable=self._seek_var,
                command=self._on_seek,
            )
            self._seek_slider.grid(row=0, column=1, sticky="ew", padx=4)

            self._time_label = ctk.CTkLabel(controls, text="00:00 / 00:00", font=ctk.CTkFont(size=11))
            self._time_label.grid(row=0, column=2, padx=(8, 0))

            self._load_video_preview()
        else:
            self._load_image()

        ctk.CTkButton(
            controls, text="Open in Default Player", width=170, height=32,
            command=lambda: open_file_default(file_path),
        ).grid(row=0, column=3, padx=(12, 0))

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ── Image display ────────────────────────────────────────────────────

    def _load_image(self):
        try:
            pil = Image.open(self.file_path)
            # Fit to window
            max_w, max_h = 880, 560
            pil.thumbnail((max_w, max_h), Image.LANCZOS)
            ctk_img = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
            self._image_label.configure(image=ctk_img, text="")
            self._ctk_img_ref = ctk_img
        except Exception as exc:
            self._image_label.configure(text=f"Cannot load image:\n{exc}")

    # ── Video display ────────────────────────────────────────────────────

    def _load_video_preview(self):
        self._cap = cv2.VideoCapture(str(self.file_path))
        if not self._cap.isOpened():
            self._image_label.configure(text="Cannot open video")
            return

        self._fps = self._cap.get(cv2.CAP_PROP_FPS) or 30
        self._total_frames = int(self._cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self._duration = self._total_frames / self._fps if self._fps > 0 else 0

        self._seek_slider.configure(to=max(1, self._total_frames))
        self._show_frame(0)
        self._update_time_label(0)

    def _show_frame(self, frame_pos: int):
        if not self._cap or not self._cap.isOpened():
            return
        self._cap.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
        ret, frame = self._cap.read()
        if not ret:
            return
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        pil = Image.fromarray(rgb)
        max_w, max_h = 880, 560
        pil.thumbnail((max_w, max_h), Image.LANCZOS)
        ctk_img = ctk.CTkImage(light_image=pil, dark_image=pil, size=pil.size)
        self._image_label.configure(image=ctk_img, text="")
        self._ctk_img_ref = ctk_img

    def _toggle_play(self):
        if self._playing:
            self._playing = False
            self._stop_event.set()
            self._play_btn.configure(text="▶ Play")
        else:
            self._playing = True
            self._stop_event.clear()
            self._play_btn.configure(text="⏸ Pause")
            threading.Thread(target=self._playback_loop, daemon=True).start()

    def _playback_loop(self):
        if not self._cap:
            return
        interval = 1.0 / self._fps
        while not self._stop_event.is_set():
            pos = int(self._cap.get(cv2.CAP_PROP_POS_FRAMES))
            if pos >= self._total_frames:
                self._cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                pos = 0

            self.after(0, self._show_frame, pos)
            self.after(0, self._seek_var.set, pos)
            self.after(0, self._update_time_label, pos)

            self._cap.set(cv2.CAP_PROP_POS_FRAMES, pos + 1)
            time.sleep(interval)

        self._playing = False
        self.after(0, lambda: self._play_btn.configure(text="▶ Play"))

    def _on_seek(self, value):
        if not self._playing:
            self._show_frame(int(float(value)))
            self._update_time_label(int(float(value)))

    def _update_time_label(self, frame_pos: int):
        if self._fps <= 0:
            return
        current = frame_pos / self._fps
        total = self._duration
        def fmt(s):
            m, s = divmod(int(s), 60)
            return f"{m:02d}:{s:02d}"
        self._time_label.configure(text=f"{fmt(current)} / {fmt(total)}")

    # ── Cleanup ──────────────────────────────────────────────────────────

    def _on_close(self):
        self._stop_event.set()
        if self._cap:
            self._cap.release()
        self.grab_release()
        self.destroy()
