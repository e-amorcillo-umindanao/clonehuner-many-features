"""
File utility helpers: type detection, human-readable sizes, safe delete, 
trash support, and open-in-explorer.
"""

import os
import sys
import shutil
import subprocess
from pathlib import Path
from typing import Tuple

from send2trash import send2trash

from .constants import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_VIDEO_EXTENSIONS


def is_image(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_IMAGE_EXTENSIONS


def is_video(path: Path) -> bool:
    return path.suffix.lower() in SUPPORTED_VIDEO_EXTENSIONS


def get_file_size_bytes(path: Path) -> int:
    try:
        return path.stat().st_size
    except OSError:
        return 0


def human_size(nbytes: int | float) -> str:
    """Return a human-readable size string (e.g. '4.2 MB')."""
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}" if unit != "B" else f"{int(nbytes)} B"
        nbytes /= 1024
    return f"{nbytes:.1f} PB"


def get_file_size_str(path: Path) -> str:
    return human_size(get_file_size_bytes(path))


def open_in_explorer(path: Path) -> None:
    """Open the parent folder in the OS file manager, selecting the file."""
    path_str = str(path)
    if sys.platform == "win32":
        subprocess.Popen(["explorer", "/select,", path_str])
    elif sys.platform == "darwin":
        subprocess.Popen(["open", "-R", path_str])
    else:
        subprocess.Popen(["xdg-open", str(path.parent)])


def safe_delete(path: Path, mode: str = "trash") -> Tuple[bool, str]:
    """
    Delete *path* using either 'trash' or 'permanent' mode.
    Returns (success, error_message).
    """
    try:
        if mode == "trash":
            send2trash(str(path))
        else:
            os.remove(path)
        return True, ""
    except Exception as exc:
        return False, str(exc)


def backup_file(src: Path, backup_dir: Path) -> Tuple[bool, str]:
    """Copy *src* into *backup_dir*, preserving the relative folder structure
    under the src's drive root. Returns (success, error_message)."""
    try:
        backup_dir.mkdir(parents=True, exist_ok=True)
        dest = backup_dir / src.name
        # Avoid overwrites by appending a counter
        counter = 1
        while dest.exists():
            stem = src.stem
            dest = backup_dir / f"{stem}_{counter}{src.suffix}"
            counter += 1
        shutil.copy2(src, dest)
        return True, str(dest)
    except Exception as exc:
        return False, str(exc)


def open_file_default(path: Path) -> None:
    """Open a file with the OS default application."""
    if sys.platform == "win32":
        os.startfile(str(path))
    elif sys.platform == "darwin":
        subprocess.Popen(["open", str(path)])
    else:
        subprocess.Popen(["xdg-open", str(path)])
