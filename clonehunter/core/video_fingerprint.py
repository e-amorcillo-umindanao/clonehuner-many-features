"""
Video near-duplicate detection via frame-sampled perceptual hashing.
"""

import threading
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import imagehash
from PIL import Image

from ..utils.constants import VIDEO_FRAME_SAMPLE_COUNT, PHASH_SIMILARITY_THRESHOLD


def _extract_frame_hashes(video_path: Path, num_frames: int = VIDEO_FRAME_SAMPLE_COUNT) -> Optional[List[imagehash.ImageHash]]:
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    if total_frames < num_frames:
        num_frames = max(1, total_frames)
    positions = [int(total_frames * (i + 1) / (num_frames + 1)) for i in range(num_frames)]
    hashes: List[imagehash.ImageHash] = []
    for pos in positions:
        cap.set(cv2.CAP_PROP_POS_FRAMES, pos)
        ret, frame = cap.read()
        if not ret:
            continue
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        hashes.append(imagehash.phash(Image.fromarray(rgb)))
    cap.release()
    return hashes if hashes else None


def _fingerprint_distance(a: List[imagehash.ImageHash], b: List[imagehash.ImageHash]) -> float:
    n = min(len(a), len(b))
    if n == 0:
        return float("inf")
    return sum(a[i] - b[i] for i in range(n)) / n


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


def find_near_duplicate_videos(
    video_paths: List[Path],
    threshold: int = PHASH_SIMILARITY_THRESHOLD,
    progress_callback: Optional[Callable[[int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> List[List[Path]]:
    fingerprints: List[Tuple[Path, List[imagehash.ImageHash]]] = []
    total = len(video_paths)

    for idx, vp in enumerate(video_paths, start=1):
        if cancel_event and cancel_event.is_set():
            return []
        fp = _extract_frame_hashes(vp)
        if fp is not None:
            fingerprints.append((vp, fp))
        if progress_callback:
            progress_callback(idx, total)

    n = len(fingerprints)
    if n < 2:
        return []

    uf = _UnionFind(n)
    for i in range(n):
        if cancel_event and cancel_event.is_set():
            return []
        for j in range(i + 1, n):
            if _fingerprint_distance(fingerprints[i][1], fingerprints[j][1]) <= threshold:
                uf.union(i, j)

    clusters: Dict[int, List[Path]] = {}
    for i in range(n):
        clusters.setdefault(uf.find(i), []).append(fingerprints[i][0])

    return [g for g in clusters.values() if len(g) > 1]
