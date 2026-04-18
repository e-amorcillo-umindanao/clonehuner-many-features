"""
MD5-based exact duplicate detection.
"""

import hashlib
import threading
from pathlib import Path
from typing import Callable, Dict, List, Optional

from ..utils.constants import HASH_CHUNK_SIZE


def compute_md5(file_path: Path) -> Optional[str]:
    """Return the hex MD5 digest of *file_path*, or None on read error."""
    hasher = hashlib.md5()
    try:
        with open(file_path, "rb") as fh:
            while True:
                chunk = fh.read(HASH_CHUNK_SIZE)
                if not chunk:
                    break
                hasher.update(chunk)
        return hasher.hexdigest()
    except (OSError, PermissionError):
        return None


def find_exact_duplicates(
    file_paths: List[Path],
    progress_callback: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> List[List[Path]]:
    """
    Hash every file and return groups of 2+ files sharing an identical MD5.
    """
    hash_map: Dict[str, List[Path]] = {}
    total = len(file_paths)

    for idx, fp in enumerate(file_paths, start=1):
        if cancel_event and cancel_event.is_set():
            return []
        digest = compute_md5(fp)
        if digest is not None:
            hash_map.setdefault(digest, []).append(fp)
        if progress_callback:
            progress_callback(idx, total)

    return [group for group in hash_map.values() if len(group) > 1]
