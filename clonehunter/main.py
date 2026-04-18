"""
Entry point for CloneHunter.
Supports both GUI mode and headless CLI mode.
"""

import argparse
import sys
from pathlib import Path

# Register HEIC/HEIF support globally before any Pillow usage
from pillow_heif import register_heif_opener
register_heif_opener()


def cli_main():
    """Parse CLI arguments and run headless scan or launch GUI."""
    parser = argparse.ArgumentParser(
        description="CloneHunter — Duplicate Media Finder & Organizer",
    )
    parser.add_argument("--scan", type=str, help="Folder to scan")
    parser.add_argument("--mode", choices=["exact", "near", "all"], default="all", help="Detection mode")
    parser.add_argument("--dry-run", action="store_true", help="Simulate only, no deletions")
    parser.add_argument("--delete-duplicates", action="store_true", help="Auto-delete all but one per group")
    parser.add_argument("--trash", action="store_true", help="Use trash instead of permanent delete")
    parser.add_argument("--export", type=str, help="Export results to CSV or PDF")
    parser.add_argument("--quality", action="store_true", help="Also run quality analysis")
    parser.add_argument("--silent", action="store_true", help="Suppress output except errors")

    args = parser.parse_args()

    # If no --scan flag, launch GUI
    if not args.scan:
        from clonehunter.app import App
        app = App()
        app.mainloop()
        return

    # ── Headless CLI mode ────────────────────────────────────────────────
    from clonehunter.core.scanner import run_scan, ScanResult
    from clonehunter.core.report_exporter import export_csv, export_pdf
    from clonehunter.utils.file_utils import safe_delete, human_size, get_file_size_bytes
    from clonehunter.utils.settings_manager import SettingsManager

    folder = Path(args.scan)
    if not folder.exists():
        print(f"Error: folder does not exist: {folder}", file=sys.stderr)
        sys.exit(1)

    near = args.mode in ("near", "all")

    def progress(step, cur, tot):
        if not args.silent:
            if tot > 0:
                print(f"\r  {step}: {cur}/{tot}", end="", flush=True)
            else:
                print(f"\n  {step}", flush=True)

    if not args.silent:
        print(f"CloneHunter — Scanning: {folder}")

    result: ScanResult = run_scan(
        folders=[folder],
        include_images=True,
        include_videos=True,
        near_duplicates=near,
        run_quality=args.quality,
        progress_callback=progress,
    )

    if not args.silent:
        print(f"\n\nFiles scanned: {result.total_files_scanned}")
        print(f"Duplicate groups: {result.total_groups}")
        print(f"Reclaimable space: {human_size(result.space_recoverable)}")

        for gid, group in enumerate(result.groups, 1):
            print(f"\n  Group {gid} ({group.match_type}):")
            for fp in group.file_paths:
                print(f"    - {fp}  ({human_size(get_file_size_bytes(fp))})")

    # Export
    if args.export:
        export_path = Path(args.export)
        if export_path.suffix.lower() == ".pdf":
            export_pdf(result.groups, export_path, str(folder), result.total_files_scanned, result.space_recoverable)
        else:
            export_csv(result.groups, export_path, result.total_files_scanned)
        if not args.silent:
            print(f"\nExported to: {export_path}")

    # Auto-delete
    if args.delete_duplicates and not args.dry_run:
        mode = "trash" if args.trash else "permanent"
        deleted = 0
        for group in result.groups:
            # Keep the first, delete the rest
            for fp in group.file_paths[1:]:
                ok, _ = safe_delete(fp, mode)
                if ok:
                    deleted += 1
        if not args.silent:
            print(f"\nDeleted {deleted} duplicate file(s) (mode: {mode})")

    if args.dry_run and not args.silent:
        print("\n[DRY RUN] No files were modified.")

    # Quality report
    if args.quality and result.quality_report and not args.silent:
        qr = result.quality_report
        print(f"\nQuality Report:")
        print(f"  Corrupted: {len(qr.corrupted)}")
        print(f"  Low quality: {len(qr.low_quality)}")
        print(f"  Blurry: {len(qr.blurry)}")
        print(f"  Screenshots: {len(qr.screenshots)}")


if __name__ == "__main__":
    cli_main()
