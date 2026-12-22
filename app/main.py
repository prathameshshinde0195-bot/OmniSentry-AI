from __future__ import annotations

import hashlib
import logging
import os
import re
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse

from app.analyzer import AnalyzerUnavailable, IncidentAnalyzer
from app.models import AnalysisResult, Incident, TelemetryEvent
from app.store import IncidentStore

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"))
logger = logging.getLogger("omnisentry")
store = IncidentStore(os.getenv("OMNISENTRY_DB", "data/incidents.db"))
analyzer = IncidentAnalyzer()


def fingerprint(event: TelemetryEvent) -> str:
    raw = "|".join((event.service_name, event.environment, event.message, event.stacktrace or ""))
    return hashlib.sha256(raw.encode()).hexdigest()


@asynccontextmanager
async def lifespan(_: FastAPI):
    yield
    if analyzer.client:
        await analyzer.client.close()


app = FastAPI(title="OmniSentry AI", version="1.0.0", description="Local-first incident triage with review-only AI guidance", lifespan=lifespan)
if os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT"):
    from opentelemetry import trace
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
    from opentelemetry.sdk.resources import Resource
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor
    from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

    provider = TracerProvider(resource=Resource.create({"service.name": "omnisentry-api"}))
    provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter()))
    trace.set_tracer_provider(provider)
    FastAPIInstrumentor.instrument_app(app)

_request_times: dict[str, deque[float]] = defaultdict(deque)


@app.middleware("http")
async def request_size_guard(request: Request, call_next):
    if request.headers.get("content-length") and int(request.headers["content-length"]) > 24_000:
        return JSONResponse(status_code=413, content={"detail": "Request body too large"})
    if request.url.path == "/v1/intercept":
        now = time.monotonic()
        peer = request.client.host if request.client else "unknown"
        window = _request_times[peer]
        while window and window[0] < now - 60:
            window.popleft()
        if len(window) >= int(os.getenv("INGESTION_RATE_PER_MINUTE", "120")):
            return JSONResponse(status_code=429, content={"detail": "Ingestion rate limit exceeded"})
        window.append(now)
    return await call_next(request)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "ai": "configured" if analyzer.client else "disabled"}


@app.post("/v1/intercept", response_model=Incident, status_code=202)
async def intercept(event: TelemetryEvent, request: Request) -> Incident:
    token = os.getenv("INGESTION_TOKEN")
    if token and request.headers.get("x-api-key") != token:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not event.message.strip() and not (event.stacktrace or "").strip():
        raise HTTPException(status_code=400, detail="An event message or stacktrace is required")
    scrubbed = event.model_copy(update={"message": re.sub(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+", r"\1=[REDACTED]", event.message), "stacktrace": re.sub(r"(?i)(api[_-]?key|token|password|secret)\s*[:=]\s*[^\s,;]+", r"\1=[REDACTED]", event.stacktrace or "") or None})
    key = fingerprint(scrubbed)
    incident, created = store.ingest(Incident(**scrubbed.model_dump(exclude={"fingerprint"}), fingerprint=key))
    logger.info("incident_ingested", extra={"incident_id": incident.id, "is_new": created})
    return incident


@app.get("/v1/incidents", response_model=list[Incident])
async def incidents(request: Request, limit: int = 100) -> list[Incident]:
    token = os.getenv("INGESTION_TOKEN")
    if token and request.headers.get("x-api-key") != token:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not 1 <= limit <= 500:
        raise HTTPException(status_code=422, detail="limit must be between 1 and 500")
    return store.list(limit)


@app.post("/v1/incidents/{incident_id}/analyze", response_model=AnalysisResult)
async def analyze_incident(incident_id: str, request: Request) -> AnalysisResult:
    token = os.getenv("INGESTION_TOKEN")
    if token and request.headers.get("x-api-key") != token:
        raise HTTPException(status_code=401, detail="Invalid API key")
    incident = store.get(incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    try:
        result = await analyzer.analyze(incident)
    except AnalyzerUnavailable as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    store.update_analysis(incident_id, result.root_cause, result.remediation)
    return result
