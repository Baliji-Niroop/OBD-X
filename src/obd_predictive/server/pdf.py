"""Offline PDF rendering of a health report payload."""

from __future__ import annotations

from datetime import datetime
from io import BytesIO
import textwrap

from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.lines import Line2D

PAGE_SIZE = (8.27, 11.69)
MARGIN_X = 0.08
LINE = 0.0165
BOTTOM = 0.07
CHARTS_PER_PAGE = 3

INK = "#1b2127"
MUTED = "#5d6872"
LINE_COLOR = "#cfd6dc"
ACCENT = "#2f6f86"
SEVERITY = {"critical": "#b3393d", "warning": "#a5731d", "info": "#4a6f93"}


def _score_color(value: float) -> str:
    return "#2f7d57" if value >= 85 else "#a5731d" if value >= 65 else "#b3393d"


def _format_when(value: str | None) -> str:
    if not value:
        return "not recorded"
    return datetime.fromisoformat(value).astimezone().strftime("%d %b %Y, %H:%M:%S")


class _Pages:
    def __init__(self, pdf: PdfPages, footer: str) -> None:
        self.pdf = pdf
        self.footer = footer
        self.count = 0
        self.fig: Figure
        self.y = 0.0
        self.new_page()

    def new_page(self) -> None:
        self.flush()
        self.count += 1
        self.fig = Figure(figsize=PAGE_SIZE)
        self.y = 0.95

    def flush(self) -> None:
        if self.count:
            self.fig.text(MARGIN_X, 0.03, self.footer, fontsize=7, color=MUTED)
            self.fig.text(1 - MARGIN_X, 0.03, f"Page {self.count}", fontsize=7, color=MUTED, ha="right")
            self.pdf.savefig(self.fig)

    def text(self, value: str, *, size: float = 9, color: str = INK, weight: str = "normal", wrap: int = 96, gap: float = 0.0) -> None:
        step = LINE * size / 9
        for line in textwrap.wrap(value, wrap) or [""]:
            if self.y < BOTTOM:
                self.new_page()
            self.fig.text(MARGIN_X, self.y, line, fontsize=size, color=color, fontweight=weight, va="top")
            self.y -= step
        self.y -= gap

    def rule(self) -> None:
        self.fig.add_artist(
            Line2D([MARGIN_X, 1 - MARGIN_X], [self.y, self.y], color=LINE_COLOR, linewidth=0.8)
        )
        self.y -= LINE * 0.8


def render_pdf(report: dict) -> bytes:
    buffer = BytesIO()
    footer = "OBD-X screening aid. Sensor patterns do not confirm mechanical faults."
    with PdfPages(buffer) as pdf:
        pages = _Pages(pdf, footer)
        _summary(pages, report)
        _charts(pages, report)
        pages.flush()
    return buffer.getvalue()


def _summary(pages: _Pages, report: dict) -> None:
    pages.text("Vehicle health report", size=20, weight="bold", gap=0.004)
    origin = report.get("source_name") or "Recorded live telemetry"
    pages.text(origin, size=10, color=MUTED)
    window = report["window"]
    if window.get("start"):
        pages.text(
            f"{_format_when(window['start'])} to {_format_when(window['end'])}  ·  {window['samples']} samples",
            size=9,
            color=MUTED,
        )
    else:
        pages.text(f"{window['samples']} rows", size=9, color=MUTED)
    pages.text(f"Source: {', '.join(report['sources'])}  ·  Generated {_format_when(report['generated_at'])}", size=9, color=MUTED, gap=0.006)

    if report["synthetic"]:
        pages.text(
            "SYNTHETIC DEMONSTRATION DATA. This is not a real vehicle and is never a diagnosis.",
            size=10,
            color=SEVERITY["critical"],
            weight="bold",
            gap=0.006,
        )

    overall = report["overall"]
    if overall["score"] is None:
        pages.text("Overall health: not scored (no supported sensor data)", size=14, weight="bold", gap=0.006)
    else:
        pages.text(f"Overall health  {overall['score']}/100  {overall['label']}", size=14, weight="bold", color=_score_color(overall["score"]), gap=0.006)

    scores = report["scores"]
    if scores:
        height = 0.035 * len(scores)
        if pages.y - height < BOTTOM:
            pages.new_page()
        axes = pages.fig.add_axes([0.28, pages.y - height, 1 - MARGIN_X - 0.28 - 0.06, height])
        names = list(scores)
        values = [scores[name] for name in names]
        axes.barh(range(len(names)), [100] * len(names), color="#e7ebee", height=0.55)
        axes.barh(range(len(names)), values, color=[_score_color(v) for v in values], height=0.55)
        axes.set_yticks(range(len(names)), names, fontsize=9)
        axes.invert_yaxis()
        axes.set_xlim(0, 100)
        axes.set_xticks([])
        for spine in axes.spines.values():
            spine.set_visible(False)
        axes.tick_params(length=0)
        for index, value in enumerate(values):
            axes.text(101, index, f"{value}/100", va="center", fontsize=9, color=INK)
        pages.y -= height + 0.025

    pages.rule()
    pages.text("Findings", size=12, weight="bold", gap=0.003)
    if report["findings"]:
        for finding in report["findings"]:
            color = SEVERITY.get(finding["severity"], INK)
            pages.text(f"[{finding['severity'].upper()}] {finding['system']}: {finding['title']}", weight="bold", color=color)
            pages.text(f"Evidence: {finding['evidence']}", size=8.5, color=INK)
            pages.text(f"Meaning: {finding['explanation']}", size=8.5, color=MUTED, gap=0.006)
    else:
        pages.text("No configured rules triggered. This does not prove the vehicle has no faults.", color=MUTED, gap=0.006)

    pages.text(f"Anomaly screening: {report['anomaly_note']}", size=8.5, color=MUTED, gap=0.004)
    for warning in report["warnings"]:
        pages.text(f"Note: {warning}", size=8.5, color=MUTED)


def _charts(pages: _Pages, report: dict) -> None:
    series = report["series"]
    if not series:
        return
    keys = list(series)
    for start in range(0, len(keys), CHARTS_PER_PAGE):
        pages.new_page()
        pages.text("Recorded signals", size=14, weight="bold", gap=0.004)
        if report["synthetic"]:
            pages.text("Synthetic demonstration data", size=9, color=SEVERITY["critical"], gap=0.004)
        chunk = keys[start:start + CHARTS_PER_PAGE]
        slot = (pages.y - BOTTOM - 0.02) / CHARTS_PER_PAGE
        for position, key in enumerate(chunk):
            item = series[key]
            top = pages.y - position * slot
            axes = pages.fig.add_axes([0.11, top - slot + 0.045, 1 - 0.11 - MARGIN_X, slot - 0.075])
            xs = [point[0] for point in item["points"]]
            ys = [point[1] for point in item["points"]]
            axes.plot(xs, ys, color=ACCENT, linewidth=1.2)
            axes.set_title(f"{item['label']} ({item['unit']})", fontsize=10, loc="left", color=INK)
            axes.set_xlabel("Seconds from start", fontsize=8, color=MUTED)
            axes.tick_params(labelsize=8, colors=MUTED)
            axes.grid(True, color=LINE_COLOR, linewidth=0.6)
            for spine in ("top", "right"):
                axes.spines[spine].set_visible(False)
            for spine in ("left", "bottom"):
                axes.spines[spine].set_color(LINE_COLOR)
