"""
Analytics Page — storage breakdown, largest files, timeline, savings report.
"""

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

import customtkinter as ctk

from ..widgets.chart_widget import ChartWidget
from ..widgets.media_viewer import MediaViewer
from ...core.scanner import ScanResult
from ...core.thumbnail import generate_thumbnail
from ...utils.file_utils import (
    get_file_size_bytes, human_size, is_image, is_video,
)
from ...utils.history_manager import HistoryManager
from ...utils.constants import LARGEST_FILES_LIMIT


class AnalyticsPage(ctk.CTkFrame):
    """Visualizes folder contents and scan stats."""

    def __init__(self, master, app_root, history: HistoryManager, **kwargs):
        super().__init__(master, fg_color="transparent", **kwargs)
        self._app = app_root
        self._history = history
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # Pie chart — storage breakdown
        self._pie_chart = ChartWidget(self, figsize=(4.5, 3.2))
        self._pie_chart.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)

        # Largest files
        self._largest_frame = ctk.CTkFrame(self)
        self._largest_frame.grid(row=0, column=1, sticky="nsew", padx=6, pady=6)
        self._largest_frame.grid_columnconfigure(0, weight=1)
        self._largest_frame.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(self._largest_frame, text="📊 Largest Files", font=ctk.CTkFont(size=14, weight="bold")).grid(row=0, column=0, padx=8, pady=(8, 4), sticky="w")
        self._largest_scroll = ctk.CTkScrollableFrame(self._largest_frame)
        self._largest_scroll.grid(row=1, column=0, sticky="nsew", padx=4, pady=(0, 4))
        self._largest_scroll.grid_columnconfigure(0, weight=1)

        # Timeline
        self._timeline = ChartWidget(self, figsize=(4.5, 3.2))
        self._timeline.grid(row=1, column=0, sticky="nsew", padx=6, pady=6)

        # Savings report
        self._savings = ChartWidget(self, figsize=(4.5, 3.2))
        self._savings.grid(row=1, column=1, sticky="nsew", padx=6, pady=6)

        self._show_placeholder()

    def _show_placeholder(self):
        """Initial placeholder content."""
        ax = self._pie_chart.figure.add_subplot(111)
        ax.set_facecolor("#2b2b2b")
        ax.text(0.5, 0.5, "Run a scan to see\nstorage breakdown", ha="center", va="center", color="gray", fontsize=12)
        ax.set_axis_off()
        self._pie_chart.refresh()

        ax2 = self._timeline.figure.add_subplot(111)
        ax2.set_facecolor("#2b2b2b")
        ax2.text(0.5, 0.5, "File timeline\nappears here", ha="center", va="center", color="gray", fontsize=12)
        ax2.set_axis_off()
        self._timeline.refresh()

        self._render_savings()

    def show_results(self, result: ScanResult):
        """Called after a scan to populate all charts."""
        self._render_pie(result)
        self._render_largest(result)
        self._render_timeline(result)
        self._render_savings()

    # ── Pie chart ────────────────────────────────────────────────────────

    def _render_pie(self, result: ScanResult):
        self._pie_chart.clear()
        ax = self._pie_chart.figure.add_subplot(111)
        ax.set_facecolor("#2b2b2b")

        img_size = sum(get_file_size_bytes(p) for p in result.image_files)
        vid_size = sum(get_file_size_bytes(p) for p in result.video_files)
        dup_size = result.space_recoverable

        sizes = [img_size, vid_size, dup_size]
        labels = [
            f"Images\n{human_size(img_size)}",
            f"Videos\n{human_size(vid_size)}",
            f"Duplicates\n{human_size(dup_size)}",
        ]
        colors = ["#4a90d9", "#e87c3e", "#d94a4a"]

        # Filter zero slices
        data = [(s, l, c) for s, l, c in zip(sizes, labels, colors) if s > 0]
        if data:
            ax.pie(
                [d[0] for d in data],
                labels=[d[1] for d in data],
                colors=[d[2] for d in data],
                autopct="%1.1f%%",
                pctdistance=0.75,
                wedgeprops={"width": 0.4},
                textprops={"color": "white", "fontsize": 9},
            )
            ax.set_title("Storage Breakdown", color="white", fontsize=13, fontweight="bold")
        else:
            ax.text(0.5, 0.5, "No data", ha="center", va="center", color="gray")
            ax.set_axis_off()

        self._pie_chart.refresh()

    # ── Largest files ────────────────────────────────────────────────────

    def _render_largest(self, result: ScanResult):
        for w in self._largest_scroll.winfo_children():
            w.destroy()

        all_files = result.image_files + result.video_files
        all_files.sort(key=lambda p: get_file_size_bytes(p), reverse=True)
        top = all_files[:LARGEST_FILES_LIMIT]

        for idx, fp in enumerate(top):
            row_frame = ctk.CTkFrame(self._largest_scroll, corner_radius=6)
            row_frame.grid(row=idx, column=0, sticky="ew", pady=2, padx=4)
            row_frame.grid_columnconfigure(1, weight=1)

            ctk.CTkLabel(row_frame, text=f"{idx+1}.", width=28, font=ctk.CTkFont(size=11)).grid(row=0, column=0, padx=4)
            name = fp.name[:30] + "…" if len(fp.name) > 30 else fp.name
            btn = ctk.CTkButton(
                row_frame, text=name, fg_color="transparent", anchor="w",
                font=ctk.CTkFont(size=11), height=24,
                command=lambda p=fp: MediaViewer(self._app, p),
            )
            btn.grid(row=0, column=1, sticky="ew", padx=4)
            ctk.CTkLabel(
                row_frame, text=human_size(get_file_size_bytes(fp)),
                font=ctk.CTkFont(size=11), text_color="gray",
            ).grid(row=0, column=2, padx=8)

    # ── Timeline ─────────────────────────────────────────────────────────

    def _render_timeline(self, result: ScanResult):
        self._timeline.clear()
        ax = self._timeline.figure.add_subplot(111)
        ax.set_facecolor("#2b2b2b")

        monthly: Dict[str, int] = defaultdict(int)
        for fp in result.image_files + result.video_files:
            try:
                mt = datetime.fromtimestamp(fp.stat().st_mtime)
                key = mt.strftime("%Y-%m")
                monthly[key] += 1
            except OSError:
                pass

        if not monthly:
            ax.text(0.5, 0.5, "No data", ha="center", va="center", color="gray")
            ax.set_axis_off()
        else:
            sorted_keys = sorted(monthly.keys())
            ax.bar(range(len(sorted_keys)), [monthly[k] for k in sorted_keys], color="#4a90d9")
            step = max(1, len(sorted_keys) // 10)
            ax.set_xticks(range(0, len(sorted_keys), step))
            ax.set_xticklabels([sorted_keys[i] for i in range(0, len(sorted_keys), step)], rotation=45, fontsize=7, color="white")
            ax.set_ylabel("Files", color="white", fontsize=9)
            ax.tick_params(colors="white")
            ax.set_title("File Timeline", color="white", fontsize=13, fontweight="bold")

        self._timeline.figure.tight_layout()
        self._timeline.refresh()

    # ── Savings report ───────────────────────────────────────────────────

    def _render_savings(self):
        self._savings.clear()
        ax = self._savings.figure.add_subplot(111)
        ax.set_facecolor("#2b2b2b")

        entries = self._history.entries
        if not entries:
            ax.text(0.5, 0.5, "No deletions yet", ha="center", va="center", color="gray", fontsize=12)
            ax.set_axis_off()
        else:
            cumulative = []
            total = 0
            dates = []
            for e in entries:
                total += e.file_size
                cumulative.append(total / (1024 * 1024))  # MB
                dates.append(e.timestamp[:10])
            ax.plot(range(len(cumulative)), cumulative, color="#2ea44f", linewidth=2)
            ax.fill_between(range(len(cumulative)), cumulative, alpha=0.15, color="#2ea44f")
            ax.set_ylabel("MB Freed", color="white", fontsize=9)
            ax.tick_params(colors="white")
            ax.set_title(
                f"Space Reclaimed: {human_size(self._history.total_space_freed)}",
                color="white", fontsize=13, fontweight="bold",
            )

        self._savings.figure.tight_layout()
        self._savings.refresh()
