"""
Thumbnail generation for UI preview cards.
"""

from pathlib import Path
from typing import Optional, Tuple

import cv2
import customtkinter as ctk
from PIL import Image, ImageDraw

from ..utils.constants import THUMBNAIL_SIZE
from ..utils.file_utils import is_video


def _placeholder(size: Tuple[int, int] = THUMBNAIL_SIZE) -> Image.Image:
    img = Image.new("RGB", size, (50, 50, 55))
    draw = ImageDraw.Draw(img)
    text = "?"
    bbox = draw.textbbox((0, 0), text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size[0] - tw) // 2, (size[1] - th) // 2), text, fill=(160, 160, 160))
    return img


def generate_thumbnail_pil(file_path: Path, size: Tuple[int, int] = THUMBNAIL_SIZE) -> Image.Image:
    """Return a Pillow Image thumbnail (no CTk dependency)."""
    pil_image: Optional[Image.Image] = None
    try:
        if is_video(file_path):
            cap = cv2.VideoCapture(str(file_path))
            if cap.isOpened():
                total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
                cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, total // 4))
                ret, frame = cap.read()
                cap.release()
                if ret:
                    pil_image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            else:
                cap.release()
        else:
            pil_image = Image.open(file_path).copy()
    except Exception:
        pil_image = None

    if pil_image is None:
        pil_image = _placeholder(size)

    pil_image.thumbnail(size, Image.LANCZOS)
    return pil_image


def generate_thumbnail(file_path: Path, size: Tuple[int, int] = THUMBNAIL_SIZE) -> ctk.CTkImage:
    """Return a CTkImage thumbnail."""
    pil_image = generate_thumbnail_pil(file_path, size)
    return ctk.CTkImage(light_image=pil_image, dark_image=pil_image, size=size)
