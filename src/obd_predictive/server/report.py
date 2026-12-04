"""Health reports from recorded live telemetry or an uploaded CSV, one shared payload."""

from __future__ import annotations

import csv
from collections.abc import Iterable
from datetime import datetime, timezone
from pathlib import Path
import tempfile
from typing import Protocol

import numpy as np
import pandas as pd

from obd_predictive.analysis.obd_analysis import (
    SIGNALS,
    LogAnalysis,
    analyze_frame,
    analyze_log,
    build_report,
    health_summary,
)

MIN_SAMPLES = 10
MAX_SERIES_POINTS = 300


class ReportError(ValueError):
    """The input cannot be turned into a report."""


class TelemetryRow(Protocol):
    parameter_id: str
    value: float | None
    timestamp: datetime
    source: str


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def unavailable(reason: str) -> dict:
    return {"available": False, "reason": reason, "generated_at": _now()}


def _series(frame: pd.DataFrame) -> dict[str, dict]:
    if "elapsed_s" in frame.columns and frame["elapsed_s"].notna().any():
        seconds = frame["elapsed_s"].astype(float)
    else:
        seconds = pd.Series(np.arange(len(frame), dtype=float), index=frame.index)
    series: dict[str, dict] = {}
    for key in SIGNALS:
        if key not in frame.columns:
            continue
        valid = frame[key].notna() & seconds.notna()
        if not valid.any():
            continue
        x, y = seconds[valid].to_numpy(), frame.loc[valid, key].to_numpy(dtype=float)
        if len(x) > MAX_SERIES_POINTS:
            keep = np.unique(np.linspace(0, len(x) - 1, MAX_SERIES_POINTS).round().astype(int))
            x, y = x[keep], y[keep]
        series[key] = {
            "unit": SIGNALS[key][1],
            "label": SIGNALS[key][0],
            "points": [[round(float(a), 3), round(float(b), 4)] for a, b in zip(x, y)],
        }
    return series


def _payload(
    log: LogAnalysis,
    *,
    sources: list[str],
    window: dict,
    source_name: str | None,
) -> dict:
    score, label = health_summary(log)
    return {
        "available": True,
        "generated_at": _now(),
        "source_name": source_name,
        "window": window,
        "sources": sources,
        "synthetic": log.synthetic,
        "overall": {"score": score, "label": label},
        "scores": log.scores,
        "findings": [
            {
                "system": finding.system,
                "severity": finding.severity,
                "title": finding.title,
                "evidence": finding.evidence,
                "explanation": finding.explanation,
            }
            for finding in log.findings
        ],
        "anomaly_note": log.anomaly_note,
        "warnings": log.warnings,
        "series": _series(log.frame),
        "report_text": build_report([log], [], None),
    }


def build_live_report(rows: Iterable[TelemetryRow], powertrain: str) -> dict:
    if powertrain != "ICE":
        return unavailable(
            "Health rules cover combustion-engine signals. Electric vehicle scoring is not configured."
        )

    records = [
        {"timestamp": row.timestamp, "parameter_id": row.parameter_id, "value": row.value, "source": row.source}
        for row in rows
        if row.parameter_id in SIGNALS
    ]
    if not records:
        return unavailable("No engine telemetry has been recorded yet. Let the source run for a few seconds.")

    long = pd.DataFrame.from_records(records)
    frame = long.pivot_table(index="timestamp", columns="parameter_id", values="value", aggfunc="last").sort_index()
    if len(frame) < MIN_SAMPLES:
        return unavailable(f"{len(frame)} samples recorded; at least {MIN_SAMPLES} are needed for a report.")
    frame["elapsed_s"] = (frame.index - frame.index[0]).total_seconds()

    sources = sorted(set(long["source"]))
    start, end = frame.index[0], frame.index[-1]
    log = analyze_frame(
        frame,
        f"live-telemetry-{end:%Y%m%d-%H%M%S}.csv",
        synthetic=sources == ["SIMULATED"],
        log_date=end.date(),
    )
    window = {"start": start.isoformat(), "end": end.isoformat(), "samples": len(frame)}
    return _payload(log, sources=sources, window=window, source_name=None)


def build_csv_report(data: bytes, filename: str) -> dict:
    name = Path(filename or "upload.csv").name or "upload.csv"
    with tempfile.TemporaryDirectory() as directory:
        path = Path(directory) / name
        path.write_bytes(data)
        try:
            log = analyze_log(path)
        except (ValueError, csv.Error, UnicodeError, pd.errors.ParserError) as error:
            raise ReportError(f"Could not read this CSV: {error}") from error
    if not log.source_columns:
        raise ReportError(
            "No supported sensor columns were recognized. Expected headers such as "
            "Engine RPM, Coolant Temperature, Voltage, Fuel Trim, Engine Load or Vehicle speed."
        )
    window = {"start": None, "end": None, "samples": len(log.frame)}
    return _payload(log, sources=["CSV"], window=window, source_name=name)
