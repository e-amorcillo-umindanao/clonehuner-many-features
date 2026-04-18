# CloneHunter 🎯

A powerful desktop media management tool that finds and removes duplicate images and videos, analyzes media quality, organizes your library, converts HEIC files, and provides storage insights — all from a clean, modern UI built with CustomTkinter.

<!-- ## Screenshots
![Duplicates Page](assets/screenshots/duplicates.png)
![Analytics Page](assets/screenshots/analytics.png)
![Converter Page](assets/screenshots/converter.png) -->

---

## Features

- **Exact & near-duplicate detection** — MD5 hashing for exact matches, perceptual hashing (pHash) for visually similar images, frame-sampled fingerprinting for videos
- **Quality analysis** — detects corrupted, blurry, low-resolution files and screenshots
- **File organizer** — auto-sort by date, bulk rename with pattern tokens, empty folder cleanup
- **Storage analytics** — pie charts, largest files list, file timeline, cumulative savings report
- **HEIC/HEIF converter** — batch convert iPhone photos to JPG or PNG with EXIF preservation
- **Safe deletion** — move to trash or permanent delete, with backup and full undo history
- **Scheduled scans** — set recurring scans on a daily, weekly, or monthly basis
- **Export reports** — CSV and PDF export of scan results
- **Command-line mode** — run headless scans from the terminal
- **Multi-folder scanning** — scan multiple directories in a single pass
- **Dry run mode** — preview what would be deleted without modifying any files

---

## Installation

### Requirements

- Python 3.10 or higher
- pip

### Setup

1. Clone the repository:
   ```bash
   git clone https://github.com/e-amorcillo-umindanao/clonehuner-many-features.git
   cd clonehuner-many-features
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the app:
   ```bash
   python -m clonehunter.main
   ```

---

## Command-Line Usage

```bash
# Full scan with all detection modes
python -m clonehunter.main --scan /path/to/folder --mode all

# Exact duplicates only, export to CSV
python -m clonehunter.main --scan /path/to/folder --mode exact --export report.csv

# Dry run (preview only, no deletions)
python -m clonehunter.main --scan /path/to/folder --dry-run

# Auto-delete duplicates (keep first, trash the rest)
python -m clonehunter.main --scan /path/to/folder --delete-duplicates --trash

# Include quality analysis
python -m clonehunter.main --scan /path/to/folder --quality

# Export results as PDF
python -m clonehunter.main --scan /path/to/folder --export report.pdf
```

---

## Tech Stack

| Component | Library |
|---|---|
| UI Framework | CustomTkinter |
| Image hashing | imagehash, Pillow |
| Video processing | OpenCV |
| HEIC support | pillow-heif |
| Charts & analytics | matplotlib |
| PDF export | reportlab |
| Trash support | Send2Trash |
| Scheduled scans | schedule |

---

## Project Structure

```
clonehunter/
├── main.py                        # Entry point (GUI + CLI)
├── app.py                         # Root window & page navigation
│
├── core/                          # Detection & processing engines
│   ├── hasher.py                  # MD5 exact duplicate detection
│   ├── phash.py                   # Perceptual hash near-duplicate detection
│   ├── video_fingerprint.py       # Frame-sampled video fingerprinting
│   ├── scanner.py                 # Scan orchestrator
│   ├── quality_analyzer.py        # Corrupted/blurry/low-res detection
│   ├── metadata_reader.py         # EXIF & video metadata extraction
│   ├── heic_converter.py          # Batch HEIC → JPG/PNG conversion
│   ├── organizer.py               # Auto-sort, bulk rename, empty folders
│   ├── report_exporter.py         # CSV & PDF export
│   ├── scheduler.py               # Background scheduled scans
│   └── thumbnail.py               # Thumbnail generation
│
├── ui/                            # User interface
│   ├── toolbar.py                 # Navigation tabs
│   ├── sidebar.py                 # Scan controls & folder picker
│   ├── progress_bar.py            # Progress feedback
│   ├── pages/                     # Application pages
│   │   ├── duplicates_page.py
│   │   ├── quality_page.py
│   │   ├── organizer_page.py
│   │   ├── converter_page.py
│   │   ├── analytics_page.py
│   │   ├── history_page.py
│   │   └── settings_page.py
│   └── widgets/                   # Reusable UI components
│       ├── file_card.py
│       ├── duplicate_group.py
│       ├── media_viewer.py
│       ├── comparison_viewer.py
│       ├── metadata_inspector.py
│       ├── confirm_dialog.py
│       └── chart_widget.py
│
└── utils/                         # Shared utilities
    ├── constants.py
    ├── file_utils.py
    ├── settings_manager.py
    └── history_manager.py
```

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

## Contributing

Pull requests are welcome. For major changes, please open an issue first to discuss what you would like to change.
