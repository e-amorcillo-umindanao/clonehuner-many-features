"""
Constants and configuration defaults for CloneHunter.
All tunable values live here so they are easy to adjust.
"""

import os
from pathlib import Path

# ── Supported file extensions ────────────────────────────────────────────────
SUPPORTED_IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp", ".tiff", ".heic", ".heif", ".hif"}
SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".flv", ".m4v"}

# ── Detection thresholds ────────────────────────────────────────────────────
PHASH_SIMILARITY_THRESHOLD = 10       # Hamming distance; lower = stricter
VIDEO_FRAME_SAMPLE_COUNT   = 8        # Frames extracted per video for fingerprinting
HASH_CHUNK_SIZE            = 8192     # Bytes per read chunk during MD5 hashing

# ── Quality analysis thresholds ──────────────────────────────────────────────
BLURRY_THRESHOLD           = 100.0    # Laplacian variance below this = blurry
LOW_RES_MIN_WIDTH          = 500      # Pixels
LOW_RES_MIN_HEIGHT         = 500      # Pixels
LOW_RES_VIDEO_MIN_HEIGHT   = 360      # Vertical resolution (360p)

# ── UI defaults ──────────────────────────────────────────────────────────────
THUMBNAIL_SIZE             = (160, 120)
LARGEST_FILES_LIMIT        = 20
HISTORY_MAX_ENTRIES        = 500

APP_TITLE                  = "CloneHunter"
APP_MIN_WIDTH              = 1200
APP_MIN_HEIGHT             = 750
SIDEBAR_WIDTH              = 280

DEFAULT_APPEARANCE         = "Dark"
DEFAULT_THEME              = "blue"

# ── Persistent data directory ────────────────────────────────────────────────
APP_DATA_DIR = Path(os.path.expanduser("~/.clonehunter"))
CONFIG_PATH  = APP_DATA_DIR / "config.json"
HISTORY_PATH = APP_DATA_DIR / "history.json"

# ── Screenshot filename patterns ────────────────────────────────────────────
SCREENSHOT_FILENAME_PATTERNS = [
    "screenshot", "screen shot", "capture", "snip", "screen_recording",
]

# ── Organizer defaults ───────────────────────────────────────────────────────
DATE_FOLDER_FORMATS = {
    "YYYY/MM":    "%Y/%m",
    "YYYY/MM/DD": "%Y/%m/%d",
    "YYYY":       "%Y",
}

RENAME_TOKENS = ["{counter}", "{original}", "{date}", "{ext}"]
