from __future__ import annotations

from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from app.analyzer import AnalyzerUnavailable
from app.models import AnalysisResult
from app.store import IncidentStore


@pytest.fixture()
def client(tmp_path, monkeypatch):
    db_file = tmp_path / "test_incidents.db"
    test_store = IncidentStore(str(db_file))
    monkeypatch.setattr(app_main, "store", test_store)
    monkeypatch.delenv("INGESTION_TOKEN", raising=False)
    monkeypatch.delenv("INGESTION_RATE_PER_MINUTE", raising=False)
    app_main._request_times.clear()
    with TestClient(app_main.app) as c:
        yield c


def test_health_endpoint(client: TestClient):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["ai"] in {"configured", "disabled"}


def test_intercept_deduplicates_and_redacts_secrets(client: TestClient, caplog):
    caplog.set_level("INFO", logger="omnisentry")
    payload = {
        "service_name": "auth-service",
        "environment": "demo",
        "severity": "error",
        "message": "Auth failed api_key=sk-fake-12345",
        "stacktrace": "ValueError: invalid token=tok_secret_99",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
    }
    first = client.post("/v1/intercept", json=payload)
    assert first.status_code == 202
    data1 = first.json()
    assert data1["occurrences"] == 1
    assert "sk-fake-12345" not in data1["message"]
    assert "api_key=[REDACTED]" in data1["message"]
    assert "tok_secret_99" not in (data1["stacktrace"] or "")
    assert "token=[REDACTED]" in (data1["stacktrace"] or "")

    second = client.post("/v1/intercept", json=payload)
    assert second.status_code == 202
    data2 = second.json()
    assert data2["id"] == data1["id"]
    assert data2["occurrences"] == 2


def test_intercept_rejects_extra_fields_and_invalid_service(client: TestClient):
    bad_extra = {
        "service_name": "checkout",
        "message": "boom",
        "unexpected_field": "nope",
    }
    assert client.post("/v1/intercept", json=bad_extra).status_code == 422

    bad_service = {
        "service_name": "bad service name!",
        "message": "boom",
    }
    assert client.post("/v1/intercept", json=bad_service).status_code == 422


def test_auth_guard_when_token_configured(client: TestClient, monkeypatch):
    monkeypatch.setenv("INGESTION_TOKEN", "super-secret-token")
    payload = {"service_name": "billing", "message": "timeout"}

    assert client.post("/v1/intercept", json=payload).status_code == 401
    assert client.get("/v1/incidents").status_code == 401

    ok = client.post(
        "/v1/intercept",
        json=payload,
        headers={"x-api-key": "super-secret-token"},
    )
    assert ok.status_code == 202
    listed = client.get("/v1/incidents", headers={"x-api-key": "super-secret-token"})
    assert listed.status_code == 200
    assert len(listed.json()) == 1


def test_incidents_limit_validation(client: TestClient):
    assert client.get("/v1/incidents?limit=0").status_code == 422
    assert client.get("/v1/incidents?limit=501").status_code == 422
    assert client.get("/v1/incidents?limit=5").status_code == 200


def test_request_size_guard_returns_413(client: TestClient):
    resp = client.post(
        "/v1/intercept",
        content="x" * 25_000,
        headers={"content-type": "application/json"},
    )
    assert resp.status_code == 413


def test_rate_limit_returns_429(client: TestClient, monkeypatch):
    monkeypatch.setenv("INGESTION_RATE_PER_MINUTE", "2")
    payload = {"service_name": "api", "message": "err"}
    assert client.post("/v1/intercept", json=payload).status_code == 202
    assert client.post("/v1/intercept", json=payload).status_code == 202
    assert client.post("/v1/intercept", json=payload).status_code == 429


def test_analyze_not_found_and_unavailable(client: TestClient, monkeypatch):
    assert client.post("/v1/incidents/nonexistent-id/analyze").status_code == 404

    created = client.post("/v1/intercept", json={"service_name": "orders", "message": "db down"}).json()

    async def fail_analyze(_incident):
        raise AnalyzerUnavailable("Set OPENAI_API_KEY to enable AI analysis")

    monkeypatch.setattr(app_main.analyzer, "analyze", fail_analyze)
    resp = client.post(f"/v1/incidents/{created['id']}/analyze")
    assert resp.status_code == 503


def test_analyze_persists_review_only_result(client: TestClient, monkeypatch):
    created = client.post("/v1/intercept", json={"service_name": "orders", "message": "db down"}).json()

    async def mock_analyze(_incident):
        return AnalysisResult(
            root_cause="Pool exhaustion",
            remediation="Inspect max_connections after human review",
            confidence=0.82,
            requires_human_review=True,
        )

    monkeypatch.setattr(app_main.analyzer, "analyze", mock_analyze)
    resp = client.post(f"/v1/incidents/{created['id']}/analyze")
    assert resp.status_code == 200
    body = resp.json()
    assert body["requires_human_review"] is True
    assert body["root_cause"] == "Pool exhaustion"

    incidents = client.get("/v1/incidents").json()
    assert incidents[0]["root_cause"] == "Pool exhaustion"
    assert incidents[0]["remediation"] == "Inspect max_connections after human review"
