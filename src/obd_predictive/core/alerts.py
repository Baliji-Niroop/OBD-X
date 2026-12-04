"""Independent safety-alert types and rule engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
import math
from typing import Iterable

from obd_predictive.core.telemetry import TelemetryRecord


class AlertSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class SafetyAlert:
    alert_id: str
    timestamp: datetime
    parameter_id: str
    measured_value: float
    unit: str | None
    threshold: float
    severity: AlertSeverity
    explanation: str
    evidence: str
    recommended_action: str
    data_source: str
    confidence: float


@dataclass
class AlertRule:
    parameter_id: str
    threshold: float
    direction: str
    severity: AlertSeverity
    explanation: str
    recommended_action: str
    hysteresis: float = 0.0
    debounce_samples: int = 1

    def __post_init__(self) -> None:
        if self.direction not in {"above", "below"}:
            raise ValueError("Alert direction must be 'above' or 'below'")
        if not math.isfinite(self.threshold):
            raise ValueError("Alert threshold must be finite")
        if self.hysteresis < 0:
            raise ValueError("Alert hysteresis cannot be negative")
        if self.debounce_samples < 1:
            raise ValueError("debounce_samples must be at least one")


@dataclass
class SafetyAlertEngine:
    rules: Iterable[AlertRule]
    cooldown_s: float = 60.0
    max_record_age_s: float = 5.0
    future_tolerance_s: float = 60.0
    _active: dict[str, bool] = field(default_factory=dict)
    _pending_samples: dict[str, int] = field(default_factory=dict)
    _last_alert: dict[str, datetime] = field(default_factory=dict)
    _unannounced: set[str] = field(default_factory=set)
    _history: list[SafetyAlert] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not math.isfinite(self.cooldown_s) or self.cooldown_s < 0:
            raise ValueError("cooldown_s must be finite and non-negative")
        if not math.isfinite(self.max_record_age_s) or self.max_record_age_s < 0:
            raise ValueError("max_record_age_s must be finite and non-negative")
        if not math.isfinite(self.future_tolerance_s) or self.future_tolerance_s < 0:
            raise ValueError("future_tolerance_s must be finite and non-negative")
        self.rules = tuple(self.rules)

    @property
    def history(self) -> tuple[SafetyAlert, ...]:
        return tuple(self._history)

    def evaluate(self, records: list[TelemetryRecord]) -> list[SafetyAlert]:
        alerts: list[SafetyAlert] = []
        now = datetime.now(timezone.utc)
        by_parameter = {record.parameter_id: record for record in records}

        for rule in self.rules:
            record = by_parameter.get(rule.parameter_id)
            if record is None or record.value is None or record.validity.value != "VALID":
                continue
            timestamp = record.timestamp
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            age_s = (now - timestamp).total_seconds()
            if age_s > self.max_record_age_s or age_s < -self.future_tolerance_s:
                continue

            active = self._active.get(rule.parameter_id, False)
            crossing = (
                record.value >= rule.threshold
                if rule.direction == "above"
                else record.value <= rule.threshold
            )

            if active:
                exit_threshold = (
                    rule.threshold - rule.hysteresis
                    if rule.direction == "above"
                    else rule.threshold + rule.hysteresis
                )
                active = crossing or (
                    record.value >= exit_threshold
                    if rule.direction == "above"
                    else record.value <= exit_threshold
                )

            if not crossing and not active:
                self._active[rule.parameter_id] = False
                self._pending_samples[rule.parameter_id] = 0
                self._unannounced.discard(rule.parameter_id)
                continue

            if not active:
                pending = self._pending_samples.get(rule.parameter_id, 0) + 1
                self._pending_samples[rule.parameter_id] = pending
                if pending < rule.debounce_samples:
                    continue
                self._active[rule.parameter_id] = True
                self._unannounced.add(rule.parameter_id)
            elif rule.parameter_id not in self._unannounced:
                self._pending_samples[rule.parameter_id] = 0
                continue

            previous = self._last_alert.get(rule.parameter_id)
            if previous is not None:
                elapsed = (now - previous).total_seconds()
                if elapsed < self.cooldown_s:
                    continue
            self._unannounced.discard(rule.parameter_id)

            alert = SafetyAlert(
                alert_id=f"{rule.parameter_id}:{rule.severity.value}",
                timestamp=now,
                parameter_id=rule.parameter_id,
                measured_value=record.value,
                unit=record.unit,
                threshold=rule.threshold,
                severity=rule.severity,
                explanation=rule.explanation,
                evidence=(
                    f"Measured {record.value:.1f} {record.unit or ''}; "
                    f"screening threshold {rule.threshold:g} {record.unit or ''}."
                ),
                recommended_action=rule.recommended_action,
                data_source=record.source.value,
                confidence=record.data_quality,
            )
            alerts.append(alert)
            self._history.append(alert)
            self._last_alert[rule.parameter_id] = now

        return alerts
