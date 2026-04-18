"""
Scan orchestrator — discovers files, runs MD5/pHash/video fingerprinting,
optionally runs quality analysis, and reports results via callbacks.
"""

import threading
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, List, Optional, Set

from ..utils.constants import SUPPORTED_IMAGE_EXTENSIONS, SUPPORTED_VIDEO_EXTENSIONS
from ..utils.file_utils import is_image, is_video, get_file_size_bytes
from ..utils.settings_manager import SettingsManager
from .hasher import find_exact_duplicates
from .phash import find_near_duplicate_images
from .video_fingerprint import find_near_duplicate_videos
from .quality_analyzer import QualityReport, run_quality_analysis


@dataclass
class DuplicateGroup:
    file_paths: List[Path]
    match_type: str   # "exact" | "near_image" | "near_video"
    similarity: Optional[float] = None

    @property
    def total_size(self) -> int:
        return sum(get_file_size_bytes(p) for p in self.file_paths)


@dataclass
class ScanResult:
    total_files_scanned: int = 0
    groups: List[DuplicateGroup] = field(default_factory=list)
    quality_report: Optional[QualityReport] = None
    image_files: List[Path] = field(default_factory=list)
    video_files: List[Path] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def total_groups(self) -> int:
        return len(self.groups)

    @property
    def space_recoverable(self) -> int:
        total = 0
        for g in self.groups:
            sizes = sorted([get_file_size_bytes(p) for p in g.file_paths], reverse=True)
            total += sum(sizes[1:])
        return total


# Step labels
STEP_DISCOVER = "Discovering files"
STEP_MD5 = "Computing MD5 hashes"
STEP_PHASH = "Computing perceptual hashes"
STEP_VIDEO = "Fingerprinting videos"
STEP_QUALITY = "Quality analysis"
STEP_DONE = "Done"


def run_scan(
    folders: List[Path],
    settings: Optional[SettingsManager] = None,
    include_images: bool = True,
    include_videos: bool = True,
    near_duplicates: bool = True,
    run_quality: bool = False,
    progress_callback: Optional[Callable[[str, int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ScanResult:
    """
    Main scan pipeline. Runs synchronously — caller must launch in a thread.
    Supports multi-folder scanning.
    """
    result = ScanResult()

    def _progress(step: str):
        def _inner(current: int, total: int):
            if progress_callback:
                progress_callback(step, current, total)
        return _inner

    # ── 1. Validate folders ──────────────────────────────────────────────
    for folder in folders:
        if settings and settings.is_protected(folder):
            result.errors.append(f"Protected folder skipped: {folder}")
            continue

    # ── 2. Discover files ────────────────────────────────────────────────
    if progress_callback:
        progress_callback(STEP_DISCOVER, 0, 0)

    image_files: List[Path] = []
    video_files: List[Path] = []

    for folder in folders:
        if not folder.exists():
            continue
        for entry in folder.rglob("*"):
            if cancel_event and cancel_event.is_set():
                return result
            if entry.name.startswith(".") or entry.is_symlink() or not entry.is_file():
                continue
            if settings and settings.is_ignored(entry):
                continue
            if include_images and is_image(entry):
                image_files.append(entry)
            elif include_videos and is_video(entry):
                video_files.append(entry)

    all_files = image_files + video_files
    result.total_files_scanned = len(all_files)
    result.image_files = image_files
    result.video_files = video_files

    if len(all_files) <= 1:
        if run_quality and all_files:
            result.quality_report = run_quality_analysis(
                image_files, video_files,
                progress_callback=_progress(STEP_QUALITY),
                cancel_event=cancel_event,
            )
        if progress_callback:
            progress_callback(STEP_DONE, 0, 0)
        return result

    # ── 3. MD5 exact duplicates ──────────────────────────────────────────
    if cancel_event and cancel_event.is_set():
        return result

    exact_groups = find_exact_duplicates(
        all_files,
        progress_callback=_progress(STEP_MD5),
        cancel_event=cancel_event,
    )

    for group in exact_groups:
        result.groups.append(DuplicateGroup(
            file_paths=group, match_type="exact", similarity=100.0,
        ))

    # ── 4. Remaining non-exact files ─────────────────────────────────────
    exact_set: Set[Path] = set()
    for g in exact_groups:
        exact_set.update(g)

    remaining_images = [f for f in image_files if f not in exact_set]
    remaining_videos = [f for f in video_files if f not in exact_set]

    # ── 5. Near-duplicate passes ─────────────────────────────────────────
    if near_duplicates:
        if remaining_images and not (cancel_event and cancel_event.is_set()):
            phash_groups = find_near_duplicate_images(
                remaining_images,
                progress_callback=_progress(STEP_PHASH),
                cancel_event=cancel_event,
            )
            for group in phash_groups:
                result.groups.append(DuplicateGroup(
                    file_paths=group, match_type="near_image",
                ))
        else:
            if progress_callback:
                progress_callback(STEP_PHASH, 0, 0)

        if remaining_videos and not (cancel_event and cancel_event.is_set()):
            video_groups = find_near_duplicate_videos(
                remaining_videos,
                progress_callback=_progress(STEP_VIDEO),
                cancel_event=cancel_event,
            )
            for group in video_groups:
                result.groups.append(DuplicateGroup(
                    file_paths=group, match_type="near_video",
                ))
        else:
            if progress_callback:
                progress_callback(STEP_VIDEO, 0, 0)
    else:
        if progress_callback:
            progress_callback(STEP_PHASH, 0, 0)
            progress_callback(STEP_VIDEO, 0, 0)

    # ── 6. Quality analysis (optional) ───────────────────────────────────
    if run_quality and not (cancel_event and cancel_event.is_set()):
        result.quality_report = run_quality_analysis(
            image_files, video_files,
            progress_callback=_progress(STEP_QUALITY),
            cancel_event=cancel_event,
        )

    # ── 7. Done ──────────────────────────────────────────────────────────
    if progress_callback:
        progress_callback(STEP_DONE, 0, 0)

    return result
