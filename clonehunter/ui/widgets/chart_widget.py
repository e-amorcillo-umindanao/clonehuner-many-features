"""
Reusable matplotlib chart embedded in a tkinter Frame (NOT CTkFrame,
to avoid the _canvas attribute conflict with CustomTkinter internals).
"""

import tkinter as tk
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


class ChartWidget(tk.Frame):
    """A plain tkinter Frame that renders a matplotlib Figure inline.
    Using tk.Frame avoids the CTkFrame._canvas collision with FigureCanvasTkAgg."""

    def __init__(self, master, figsize=(5, 3.5), dpi=100, **kwargs):
        bg = "#2b2b2b"
        super().__init__(master, bg=bg, **kwargs)
        self._fig = Figure(figsize=figsize, dpi=dpi)
        self._fig.patch.set_facecolor(bg)
        self._canvas_widget: Optional[FigureCanvasTkAgg] = None
        self._render()

    @property
    def figure(self) -> Figure:
        return self._fig

    def _render(self):
        if self._canvas_widget:
            self._canvas_widget.get_tk_widget().destroy()
        self._canvas_widget = FigureCanvasTkAgg(self._fig, master=self)
        self._canvas_widget.draw()
        self._canvas_widget.get_tk_widget().pack(fill="both", expand=True)

    def refresh(self):
        """Re-draw after updating the figure externally."""
        if self._canvas_widget:
            self._canvas_widget.draw()

    def clear(self):
        self._fig.clf()
        self.refresh()
