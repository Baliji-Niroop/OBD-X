"""Structured DTC and diagnostic finding types."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum


class DiagnosticSeverity(str, Enum):
    INFORMATION = "INFORMATION"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class DTCEvent:
    code: str
    severity: DiagnosticSeverity
    category: str
    description: str
    evidence: tuple[str, ...]
    inspection_steps: tuple[str, ...]
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    source: str = "UNVERIFIED"
    data_quality: float = 0.0


def validate_dtc_code(code: str) -> bool:
    """Validate a standard OBD DTC shape without inventing a fault description."""
    return re.fullmatch(r"[PBCU][0-9A-F]{4}", code.strip().upper()) is not None


def build_dtc_event(
    code: str,
    source: str,
    data_quality: float,
) -> DTCEvent:
    """Create a traceable DTC event for a future verified hardware response."""
    normalized = code.strip().upper()
    if not validate_dtc_code(normalized):
        raise ValueError(f"Invalid DTC code format: {code}")
    if not 0 <= data_quality <= 1:
        raise ValueError("DTC data quality must be between 0 and 1")
    category = {
        "P": "Powertrain",
        "C": "Chassis",
        "B": "Body",
        "U": "Network",
    }[normalized[0]]
    return DTCEvent(
        code=normalized,
        severity=DiagnosticSeverity.INFORMATION,
        category=category,
        description="Code received; manufacturer-specific definition is unavailable.",
        evidence=(f"Decoder result: {normalized}", f"Source: {source}"),
        inspection_steps=("Verify the code with a compatible diagnostic tool.",),
        source=source,
        data_quality=data_quality,
    )
