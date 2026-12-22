from __future__ import annotations

from datetime import datetime, timezone

from app.models import Incident, Severity
from app.store import IncidentStore


def test_store_ingest_deduplicate_and_list(tmp_path):
    store = IncidentStore(str(tmp_path / "incidents.db"))
    inc1 = Incident(
        service_name="checkout",
        environment="prod",
        severity=Severity.CRITICAL,
        message="Connection timeout",
        fingerprint="fp-1",
    )
    stored, created = store.ingest(inc1)
    assert created is True
    assert stored.occurrences == 1

    inc2 = Incident(
        service_name="checkout",
        environment="prod",
        severity=Severity.CRITICAL,
        message="Connection timeout",
        fingerprint="fp-1",
    )
    dup, created_dup = store.ingest(inc2)
    assert created_dup is False
    assert dup.id == stored.id
    assert dup.occurrences == 2

    items = store.list(limit=10)
    assert len(items) == 1
    assert items[0].occurrences == 2


def test_store_update_analysis_and_missing_id(tmp_path):
    store = IncidentStore(str(tmp_path / "incidents.db"))
    assert store.get("missing") is None
    assert store.update_analysis("missing", "rc", "fix") is None

    inc = Incident(
        service_name="payments",
        message="502 from upstream",
        fingerprint="fp-2",
        occurred_at=datetime.now(timezone.utc),
    )
    store.ingest(inc)
    updated = store.update_analysis(inc.id, "Upstream gateway reset", "Verify upstream health")
    assert updated is not None
    assert updated.root_cause == "Upstream gateway reset"
    assert updated.remediation == "Verify upstream health"
