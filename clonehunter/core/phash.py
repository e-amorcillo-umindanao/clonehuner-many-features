"""
Perceptual hashing for near-duplicate image detection.
Uses imagehash.phash and union-find clustering.
"""

import threading
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import imagehash
from PIL import Image

from ..utils.constants import PHASH_SIMILARITY_THRESHOLD


def compute_phash(file_path: Path) -> Optional[imagehash.ImageHash]:
    try:
        with Image.open(file_path) as img:
            return imagehash.phash(img)
    except Exception:
        return None


class _UnionFind:
    def __init__(self, n: int):
        self.parent = list(range(n))
        self.rank = [0] * n

    def find(self, x: int) -> int:
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a: int, b: int) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.rank[ra] < self.rank[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra
        if self.rank[ra] == self.rank[rb]:
            self.rank[ra] += 1


def find_near_duplicate_images(
    image_paths: List[Path],
    threshold: int = PHASH_SIMILARITY_THRESHOLD,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> List[List[Path]]:
    """Compute pHash, cluster by Hamming distance ≤ threshold."""
    hashes: List[Tuple[Path, imagehash.ImageHash]] = []
    total = len(image_paths)

    for idx, fp in enumerate(image_paths, start=1):
        if cancel_event and cancel_event.is_set():
            return []
        h = compute_phash(fp)
        if h is not None:
            hashes.append((fp, h))
        if progress_callback:
            progress_callback(idx, total)

    n = len(hashes)
    if n < 2:
        return []

    uf = _UnionFind(n)
    for i in range(n):
        if cancel_event and cancel_event.is_set():
            return []
        for j in range(i + 1, n):
            if hashes[i][1] - hashes[j][1] <= threshold:
                uf.union(i, j)

    clusters: Dict[int, List[Path]] = {}
    for i in range(n):
        clusters.setdefault(uf.find(i), []).append(hashes[i][0])

    return [g for g in clusters.values() if len(g) > 1]
