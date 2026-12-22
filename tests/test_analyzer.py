from __future__ import annotations

import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from app.analyzer import AnalyzerUnavailable, IncidentAnalyzer
from app.models import Incident, Severity


def _sample_incident() -> Incident:
    return Incident(
        service_name="checkout",
        environment="demo",
        severity=Severity.ERROR,
        message="Database timeout",
        stacktrace="TimeoutError: connection wait exceeded",
        fingerprint="fp-analyzer",
    )


def test_analyzer_raises_without_api_key(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    analyzer = IncidentAnalyzer()
    assert analyzer.client is None
    with pytest.raises(AnalyzerUnavailable):
        asyncio.run(analyzer.analyze(_sample_incident()))


def test_analyzer_enforces_requires_human_review(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    analyzer = IncidentAnalyzer()
    payload = json.dumps(
        {
            "root_cause": "Pool limit too low",
            "remediation": "Review pool sizing config",
            "confidence": 0.77,
            "requires_human_review": False,
        }
    )
    fake_response = SimpleNamespace(
        choices=[SimpleNamespace(message=SimpleNamespace(content=payload))]
    )
    fake_client = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(create=AsyncMock(return_value=fake_response))
        )
    )
    analyzer.client = fake_client

    result = asyncio.run(analyzer.analyze(_sample_incident()))
    assert result.requires_human_review is True
    assert result.root_cause == "Pool limit too low"
    assert result.confidence == pytest.approx(0.77)
