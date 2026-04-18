"""
Quality analysis: corrupted files, low-res, blurry, and screenshot detection.
"""

import threading
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image

from ..utils.constants import (
    BLURRY_THRESHOLD,
    LOW_RES_MIN_HEIGHT,
    LOW_RES_MIN_WIDTH,
    LOW_RES_VIDEO_MIN_HEIGHT,
    SCREENSHOT_FILENAME_PATTERNS,
)
from ..utils.file_utils import is_image, is_video


# ── Result types ─────────────────────────────────────────────────────────────

class QualityIssue:
    def __init__(self, path: Path, issue: str, detail: str = ""):
        self.path = path
        self.issue = issue
        self.detail = detail


class QualityReport:
    def __init__(self):
        self.corrupted: List[QualityIssue] = []
        self.low_quality: List[QualityIssue] = []
        self.blurry: List[QualityIssue] = []
        self.screenshots: List[QualityIssue] = []


# ── Detection functions ─────────────────────────────────────────────────────

def check_corrupted_image(path: Path) -> Optional[QualityIssue]:
    try:
        with Image.open(path) as img:
            img.verify()
        return None
    except Exception as exc:
        return QualityIssue(path, "corrupted", str(exc))


def check_corrupted_video(path: Path) -> Optional[QualityIssue]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return QualityIssue(path, "corrupted", "Cannot open video")
    ret, _ = cap.read()
    cap.release()
    if not ret:
        return QualityIssue(path, "corrupted", "Cannot read first frame")
    return None


def check_low_res_image(path: Path) -> Optional[QualityIssue]:
    try:
        with Image.open(path) as img:
            w, h = img.size
        if w < LOW_RES_MIN_WIDTH or h < LOW_RES_MIN_HEIGHT:
            return QualityIssue(path, "low_quality", f"{w}×{h}")
    except Exception:
        pass
    return None


def check_low_res_video(path: Path) -> Optional[QualityIssue]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return None
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    cap.release()
    if h < LOW_RES_VIDEO_MIN_HEIGHT:
        return QualityIssue(path, "low_quality", f"{w}×{h}")
    return None


def check_blurry(path: Path) -> Optional[Tuple[QualityIssue, float]]:
    """Returns (issue, sharpness_score) or None."""
    try:
        img_cv = cv2.imread(str(path))
        if img_cv is None:
            return None
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        variance = cv2.Laplacian(gray, cv2.CV_64F).var()
        if variance < BLURRY_THRESHOLD:
            return QualityIssue(path, "blurry", f"Sharpness: {variance:.1f}"), variance
    except Exception:
        pass
    return None


def check_screenshot(path: Path) -> Optional[QualityIssue]:
    """Heuristic screenshot detection via filename patterns and EXIF absence."""
    name_lower = path.stem.lower()
    name_match = any(p in name_lower for p in SCREENSHOT_FILENAME_PATTERNS)

    has_camera_exif = False
    try:
        with Image.open(path) as img:
            exif = img.getexif()
            # Tag 271 = Make, Tag 272 = Model
            if exif and (exif.get(271) or exif.get(272)):
                has_camera_exif = True
    except Exception:
        pass

    if name_match:
        return QualityIssue(path, "screenshot", "Filename pattern match")
    if not has_camera_exif:
        try:
            with Image.open(path) as img:
                w, h = img.size
            ratio = w / h if h else 0
            common_ratios = [16/9, 16/10, 4/3, 9/16, 10/16, 3/4]
            if any(abs(ratio - r) < 0.05 for r in common_ratios):
                return QualityIssue(path, "screenshot", "No camera EXIF + common screen ratio")
        except Exception:
            pass
    return None


# ── Full quality scan ────────────────────────────────────────────────────────

def run_quality_analysis(
    image_paths: List[Path],
    video_paths: List[Path],
    progress_callback: Optional[Callable[[str, int, int], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> QualityReport:
    report = QualityReport()
    all_files = image_paths + video_paths
    total = len(all_files)

    for idx, fp in enumerate(all_files, start=1):
        if cancel_event and cancel_event.is_set():
            return report

        if is_image(fp):
            # Corrupted
            issue = check_corrupted_image(fp)
            if issue:
                report.corrupted.append(issue)
                if progress_callback:
                    progress_callback("Quality analysis", idx, total)
                continue  # skip other checks for corrupted files

            # Low-res
            issue = check_low_res_image(fp)
            if issue:
                report.low_quality.append(issue)

            # Blurry
            result = check_blurry(fp)
            if result:
                report.blurry.append(result[0])

            # Screenshot
            issue = check_screenshot(fp)
            if issue:
                report.screenshots.append(issue)

        elif is_video(fp):
            issue = check_corrupted_video(fp)
            if issue:
                report.corrupted.append(issue)
                if progress_callback:
                    progress_callback("Quality analysis", idx, total)
                continue

            issue = check_low_res_video(fp)
            if issue:
                report.low_quality.append(issue)

        if progress_callback:
            progress_callback("Quality analysis", idx, total)

    # Sort blurry by sharpness (already stored in detail)
    report.blurry.sort(key=lambda q: float(q.detail.split(": ")[1]) if ": " in q.detail else 0)

    return report
