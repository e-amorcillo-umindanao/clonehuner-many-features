"""
EXIF and file metadata extraction.
"""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import cv2
from PIL import Image
from PIL.ExifTags import TAGS

from ..utils.file_utils import is_video, get_file_size_bytes, human_size


def _safe_exif(img: Image.Image) -> Dict[str, Any]:
    """Extract EXIF tags as {tag_name: value} dict."""
    result: Dict[str, Any] = {}
    try:
        raw = img.getexif()
        if raw:
            for tag_id, value in raw.items():
                name = TAGS.get(tag_id, str(tag_id))
                try:
                    result[name] = str(value)
                except Exception:
                    result[name] = repr(value)
    except Exception:
        pass
    return result


def read_image_metadata(path: Path) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "file_name": path.name,
        "full_path": str(path),
        "file_size": human_size(get_file_size_bytes(path)),
        "file_type": path.suffix.lower(),
        "date_created": "",
        "date_modified": "",
    }
    try:
        stat = path.stat()
        meta["date_created"] = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        meta["date_modified"] = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    except OSError:
        pass

    try:
        with Image.open(path) as img:
            meta["width"] = img.width
            meta["height"] = img.height
            meta["resolution"] = f"{img.width} × {img.height}"
            meta["color_mode"] = img.mode
            dpi = img.info.get("dpi")
            if dpi:
                meta["dpi"] = f"{dpi[0]} × {dpi[1]}"
            meta["exif"] = _safe_exif(img)
    except Exception:
        meta["resolution"] = "N/A"
        meta["exif"] = {}

    return meta


def read_video_metadata(path: Path) -> Dict[str, Any]:
    meta: Dict[str, Any] = {
        "file_name": path.name,
        "full_path": str(path),
        "file_size": human_size(get_file_size_bytes(path)),
        "file_type": path.suffix.lower(),
        "date_created": "",
        "date_modified": "",
    }
    try:
        stat = path.stat()
        meta["date_created"] = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        meta["date_modified"] = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
    except OSError:
        pass

    cap = cv2.VideoCapture(str(path))
    if cap.isOpened():
        w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        duration = frame_count / fps if fps > 0 else 0
        codec_int = int(cap.get(cv2.CAP_PROP_FOURCC))
        codec = "".join([chr((codec_int >> 8 * i) & 0xFF) for i in range(4)])
        cap.release()

        mins, secs = divmod(int(duration), 60)
        hrs, mins = divmod(mins, 60)
        meta["resolution"] = f"{w} × {h}"
        meta["width"] = w
        meta["height"] = h
        meta["fps"] = f"{fps:.1f}"
        meta["duration"] = f"{hrs:02d}:{mins:02d}:{secs:02d}" if hrs else f"{mins:02d}:{secs:02d}"
        meta["duration_seconds"] = duration
        meta["codec"] = codec.strip("\x00")
        meta["frame_count"] = frame_count
    else:
        cap.release()
        meta["resolution"] = "N/A"

    return meta


def read_metadata(path: Path) -> Dict[str, Any]:
    """Auto-detect file type and return metadata dict."""
    if is_video(path):
        return read_video_metadata(path)
    return read_image_metadata(path)


def get_file_date(path: Path) -> Optional[datetime]:
    """Best-effort date extraction: EXIF DateTimeOriginal → mtime."""
    if not is_video(path):
        try:
            with Image.open(path) as img:
                exif = img.getexif()
                # Tag 36867 = DateTimeOriginal
                dt_str = exif.get(36867) or exif.get(306)  # 306 = DateTime
                if dt_str:
                    return datetime.strptime(str(dt_str), "%Y:%m:%d %H:%M:%S")
        except Exception:
            pass
    try:
        return datetime.fromtimestamp(path.stat().st_mtime)
    except OSError:
        return None
