from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field, field_validator


class Severity(StrEnum):
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class TelemetryEvent(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    service_name: str = Field(min_length=1, max_length=100, pattern=r"^[\w.-]+$")
    environment: str = Field(default="development", min_length=1, max_length=40)
    severity: Severity = Severity.ERROR
    message: str = Field(min_length=1, max_length=4000)
    stacktrace: str | None = Field(default=None, max_length=16000)
    fingerprint: str | None = Field(default=None, max_length=128)
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @field_validator("occurred_at")
    @classmethod
    def ensure_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value


class Incident(TelemetryEvent):
    id: str = Field(default_factory=lambda: str(uuid4()))
    received_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    occurrences: int = 1
    status: str = "open"
    root_cause: str | None = None
    remediation: str | None = None


class AnalysisResult(BaseModel):
    root_cause: str
    remediation: str
    confidence: float = Field(ge=0, le=1)
    requires_human_review: bool = True
