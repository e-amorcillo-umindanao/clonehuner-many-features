"""
Batch HEIC/HEIF → JPG/PNG conversion engine.
"""

import os
import shutil
import threading
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from PIL import Image

from ..utils.file_utils import is_image, get_file_size_bytes, human_size
from ..core.metadata_reader import get_file_date

HEIC_EXTENSIONS = {".heic", ".heif", ".hif"}


@dataclass
class ConversionResult:
    source: Path
    output: Optional[Path] = None
    success: bool = False
    error: str = ""


@dataclass
class ConversionSummary:
    total: int = 0
    succeeded: int = 0
    failed: int = 0
    results: List[ConversionResult] = field(default_factory=list)

    @property
    def space_saved(self) -> int:
        saved = 0
        for r in self.results:
            if r.success and r.output and r.output.exists():
                src_size = get_file_size_bytes(r.source) if r.source.exists() else 0
                out_size = get_file_size_bytes(r.output)
                saved += max(0, src_size - out_size)
        return saved


def find_heic_files(folder: Path, include_subfolders: bool = True) -> List[Path]:
    """Find all HEIC/HEIF files in a folder."""
    files: List[Path] = []
    if include_subfolders:
        for entry in folder.rglob("*"):
            if entry.is_file() and entry.suffix.lower() in HEIC_EXTENSIONS:
                files.append(entry)
    else:
        for entry in folder.iterdir():
            if entry.is_file() and entry.suffix.lower() in HEIC_EXTENSIONS:
                files.append(entry)
    return sorted(files)


def _build_output_path(
    source: Path,
    source_root: Path,
    output_folder: Optional[Path],
    target_format: str,
    naming_mode: str,
    naming_value: str,
    counter: int,
    counter_padding: int,
    mirror_structure: bool,
) -> Path:
    """Compute the output path for a single file."""
    ext = f".{target_format.lower()}"

    # Determine file name
    if naming_mode == "suffix":
        stem = f"{source.stem}{naming_value}"
    elif naming_mode == "pattern":
        file_date = get_file_date(source)
        date_str = file_date.strftime("%Y%m%d") if file_date else "nodate"
        stem = naming_value
        stem = stem.replace("{counter}", str(counter).zfill(counter_padding))
        stem = stem.replace("{original}", source.stem)
        stem = stem.replace("{date}", date_str)
        stem = stem.replace("{ext}", ext)
        if stem.endswith(ext):
            return _resolve_dest(source, source_root, output_folder, stem, mirror_structure)
    else:
        stem = source.stem

    filename = f"{stem}{ext}"
    return _resolve_dest(source, source_root, output_folder, filename, mirror_structure)


def _resolve_dest(
    source: Path,
    source_root: Path,
    output_folder: Optional[Path],
    filename: str,
    mirror_structure: bool,
) -> Path:
    if output_folder is None:
        # Same folder as source
        return source.parent / filename

    if mirror_structure:
        try:
            rel = source.parent.relative_to(source_root)
        except ValueError:
            rel = Path()
        dest_dir = output_folder / rel
    else:
        dest_dir = output_folder

    return dest_dir / filename


def convert_single(
    source: Path,
    output_path: Path,
    target_format: str = "JPEG",
    quality: int = 90,
    preserve_exif: bool = True,
    delete_original: bool = False,
    skip_existing: bool = True,
) -> ConversionResult:
    """Convert a single HEIC file to JPG/PNG."""
    result = ConversionResult(source=source)

    try:
        # Skip if output already exists
        if skip_existing and output_path.exists():
            result.output = output_path
            result.success = True
            result.error = "Skipped (already exists)"
            return result

        # Open and convert
        with Image.open(source) as img:
            # Convert to RGB (HEIC may use other modes)
            rgb_img = img.convert("RGB")

            # Extract EXIF before saving
            exif_bytes = None
            if preserve_exif:
                try:
                    exif_data = img.getexif()
                    if exif_data:
                        import io
                        exif_bytes = exif_data.tobytes()
                except Exception:
                    exif_bytes = None

            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)

            # Save
            save_kwargs = {}
            if target_format.upper() == "JPEG":
                save_kwargs["quality"] = quality
                save_kwargs["optimize"] = True
            if exif_bytes and target_format.upper() == "JPEG":
                save_kwargs["exif"] = exif_bytes

            rgb_img.save(output_path, format=target_format.upper(), **save_kwargs)

        # Verify output
        if not output_path.exists() or get_file_size_bytes(output_path) == 0:
            result.error = "Output file missing or empty after save"
            return result

        # Verify output is readable
        try:
            with Image.open(output_path) as verify_img:
                verify_img.verify()
        except Exception as exc:
            result.error = f"Output file is corrupt: {exc}"
            # Clean up corrupt output
            try:
                output_path.unlink()
            except Exception:
                pass
            return result

        result.output = output_path
        result.success = True

        # Delete original only after verified output
        if delete_original:
            try:
                source.unlink()
            except Exception as exc:
                result.error = f"Converted OK but failed to delete original: {exc}"

    except Exception as exc:
        result.error = str(exc)

    return result


def convert_batch(
    files: List[Path],
    source_root: Path,
    output_folder: Optional[Path],
    target_format: str = "JPEG",
    quality: int = 90,
    preserve_exif: bool = True,
    delete_original: bool = False,
    skip_existing: bool = True,
    naming_mode: str = "keep",        # "keep" | "suffix" | "pattern"
    naming_value: str = "_converted",
    counter_padding: int = 3,
    mirror_structure: bool = False,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
    cancel_event: Optional[threading.Event] = None,
) -> ConversionSummary:
    """Convert a batch of HEIC files. Runs synchronously — call from a thread."""
    summary = ConversionSummary(total=len(files))

    for idx, fp in enumerate(files, start=1):
        if cancel_event and cancel_event.is_set():
            break

        output_path = _build_output_path(
            fp, source_root, output_folder, target_format,
            naming_mode, naming_value, idx, counter_padding, mirror_structure,
        )

        result = convert_single(
            fp, output_path, target_format, quality,
            preserve_exif, delete_original, skip_existing,
        )

        summary.results.append(result)
        if result.success:
            summary.succeeded += 1
        else:
            summary.failed += 1

        if progress_callback:
            progress_callback(idx, len(files), fp.name)

    return summary
