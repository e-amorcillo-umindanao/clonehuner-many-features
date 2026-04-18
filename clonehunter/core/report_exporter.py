"""
CSV and PDF report export for scan results.
"""

import csv
from datetime import datetime
from pathlib import Path
from typing import List, TYPE_CHECKING

from ..utils.file_utils import get_file_size_bytes, human_size

if TYPE_CHECKING:
    from .scanner import DuplicateGroup


def export_csv(
    groups: List["DuplicateGroup"],
    output_path: Path,
    total_scanned: int = 0,
) -> None:
    """Write one row per duplicate file to a CSV."""
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Group ID", "Match Type", "File Path", "File Name",
            "File Size", "Date Modified", "Flagged For Deletion",
        ])
        for gid, group in enumerate(groups, start=1):
            for fp in group.file_paths:
                try:
                    mtime = datetime.fromtimestamp(fp.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S")
                except OSError:
                    mtime = ""
                writer.writerow([
                    gid,
                    group.match_type,
                    str(fp),
                    fp.name,
                    human_size(get_file_size_bytes(fp)),
                    mtime,
                    "",
                ])


def export_pdf(
    groups: List["DuplicateGroup"],
    output_path: Path,
    folder_name: str = "",
    total_scanned: int = 0,
    reclaimable: int = 0,
) -> None:
    """Generate a PDF scan report using reportlab."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib.styles import getSampleStyleSheet

    doc = SimpleDocTemplate(str(output_path), pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    # Header
    elements.append(Paragraph(
        f"CloneHunter Scan Report — {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        styles["Title"],
    ))
    if folder_name:
        elements.append(Paragraph(f"Folder: {folder_name}", styles["Normal"]))
    elements.append(Spacer(1, 6 * mm))

    # Summary
    elements.append(Paragraph("Summary", styles["Heading2"]))
    summary_data = [
        ["Files Scanned", str(total_scanned)],
        ["Duplicate Groups", str(len(groups))],
        ["Reclaimable Space", human_size(reclaimable)],
    ]
    t = Table(summary_data, colWidths=[120, 200])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#2d2d2d")),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 8 * mm))

    # Groups
    for gid, group in enumerate(groups, start=1):
        elements.append(Paragraph(
            f"Group {gid} — {group.match_type.replace('_', ' ').title()} ({len(group.file_paths)} files)",
            styles["Heading3"],
        ))
        rows = [["File Name", "Size", "Path"]]
        for fp in group.file_paths:
            rows.append([fp.name, human_size(get_file_size_bytes(fp)), str(fp.parent)])
        gt = Table(rows, colWidths=[140, 60, 280])
        gt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#3a3a5c")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.HexColor("#f5f5f5"), colors.white]),
            ("TEXTCOLOR", (0, 1), (-1, -1), colors.black),
        ]))
        elements.append(gt)
        elements.append(Spacer(1, 4 * mm))

    doc.build(elements)
