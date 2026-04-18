"""
Organizer: auto-sort by date, bulk rename, empty folder cleanup.
"""

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from .metadata_reader import get_file_date
from ..utils.constants import DATE_FOLDER_FORMATS
from ..utils.file_utils import is_image, is_video


# ── Auto-sort by date ────────────────────────────────────────────────────────

def plan_auto_sort(
    source_folder: Path,
    dest_folder: Path,
    date_format_key: str = "YYYY/MM",
    unsorted_action: str = "unsorted",  # "skip" | "unsorted"
) -> List[Tuple[Path, Path]]:
    """
    Return a list of (source_path, destination_path) moves without executing them.
    """
    fmt = DATE_FOLDER_FORMATS.get(date_format_key, "%Y/%m")
    moves: List[Tuple[Path, Path]] = []

    for entry in source_folder.rglob("*"):
        if not entry.is_file() or entry.name.startswith(".") or entry.is_symlink():
            continue
        if not (is_image(entry) or is_video(entry)):
            continue

        file_date = get_file_date(entry)
        if file_date:
            sub = file_date.strftime(fmt)
        elif unsorted_action == "unsorted":
            sub = "Unsorted"
        else:
            continue  # skip

        target = dest_folder / sub / entry.name
        # Avoid overwrite collisions
        counter = 1
        while target.exists():
            target = dest_folder / sub / f"{entry.stem}_{counter}{entry.suffix}"
            counter += 1
        moves.append((entry, target))

    return moves


def execute_auto_sort(
    moves: List[Tuple[Path, Path]],
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> List[str]:
    """Execute the planned moves. Returns a list of error messages."""
    errors: List[str] = []
    total = len(moves)
    for idx, (src, dst) in enumerate(moves, start=1):
        try:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(src), str(dst))
        except Exception as exc:
            errors.append(f"{src.name}: {exc}")
        if progress_callback:
            progress_callback(idx, total)
    return errors


# ── Empty folder cleaner ─────────────────────────────────────────────────────

def find_empty_folders(root: Path) -> List[Path]:
    """Return all folders under *root* that contain zero files (recursive)."""
    empty: List[Path] = []
    for dirpath, dirnames, filenames in os.walk(root, topdown=False):
        p = Path(dirpath)
        if p == root:
            continue
        if not filenames and not any((p / d).exists() and any((p / d).iterdir()) for d in dirnames):
            # Check it's truly empty (no files anywhere underneath)
            has_any_file = False
            for _, _, fns in os.walk(p):
                if fns:
                    has_any_file = True
                    break
            if not has_any_file:
                empty.append(p)
    return sorted(empty)


def delete_empty_folders(folders: List[Path]) -> List[str]:
    """Remove each folder. Returns error messages for failures."""
    errors: List[str] = []
    # Sort deepest-first to avoid parent-before-child issues
    for folder in sorted(folders, key=lambda p: len(p.parts), reverse=True):
        try:
            shutil.rmtree(folder)
        except Exception as exc:
            errors.append(f"{folder}: {exc}")
    return errors


# ── Bulk rename ──────────────────────────────────────────────────────────────

def plan_bulk_rename(
    folder: Path,
    pattern: str,
    sort_by: str = "name",            # "name" | "date" | "size"
    counter_start: int = 1,
    counter_padding: int = 3,
    file_type_filter: str = "all",    # "all" | "images" | "videos"
) -> List[Tuple[Path, Path]]:
    """
    Return a list of (old_path, new_path) based on the naming pattern.
    Pattern tokens: {counter}, {original}, {date}, {ext}
    """
    files: List[Path] = []
    for entry in sorted(folder.iterdir()):
        if not entry.is_file() or entry.name.startswith("."):
            continue
        if file_type_filter == "images" and not is_image(entry):
            continue
        if file_type_filter == "videos" and not is_video(entry):
            continue
        if file_type_filter == "all" and not (is_image(entry) or is_video(entry)):
            continue
        files.append(entry)

    # Sort
    if sort_by == "date":
        files.sort(key=lambda p: p.stat().st_mtime)
    elif sort_by == "size":
        files.sort(key=lambda p: p.stat().st_size)
    else:
        files.sort(key=lambda p: p.name.lower())

    renames: List[Tuple[Path, Path]] = []
    for idx, fp in enumerate(files):
        counter = counter_start + idx
        file_date = get_file_date(fp)
        date_str = file_date.strftime("%Y%m%d") if file_date else "nodate"

        new_name = pattern
        new_name = new_name.replace("{counter}", str(counter).zfill(counter_padding))
        new_name = new_name.replace("{original}", fp.stem)
        new_name = new_name.replace("{date}", date_str)
        new_name = new_name.replace("{ext}", fp.suffix)

        # Ensure extension is present
        if not Path(new_name).suffix:
            new_name += fp.suffix

        new_path = fp.parent / new_name
        renames.append((fp, new_path))

    return renames


def execute_bulk_rename(
    renames: List[Tuple[Path, Path]],
    progress_callback: Optional[Callable[[int, int], None]] = None,
) -> List[str]:
    """Execute the planned renames. Returns error messages."""
    errors: List[str] = []
    total = len(renames)
    for idx, (old, new) in enumerate(renames, start=1):
        try:
            os.rename(old, new)
        except Exception as exc:
            errors.append(f"{old.name}: {exc}")
        if progress_callback:
            progress_callback(idx, total)
    return errors
