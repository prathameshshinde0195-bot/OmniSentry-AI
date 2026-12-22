from __future__ import annotations

import argparse
import os
import sys

import requests

SAMPLE_EVENTS = [
    {
        "service_name": "checkout",
        "environment": "demo",
        "severity": "critical",
        "message": "Database connection pool exhausted after 5000ms",
        "stacktrace": "TimeoutError: acquire connection from pool 'primary'",
    },
    {
        "service_name": "checkout",
        "environment": "demo",
        "severity": "critical",
        "message": "Database connection pool exhausted after 5000ms",
        "stacktrace": "TimeoutError: acquire connection from pool 'primary'",
    },
    {
        "service_name": "auth-gateway",
        "environment": "demo",
        "severity": "error",
        "message": "Token refresh failed api_key=sk-demo-not-real-12345",
        "stacktrace": "ValueError: expired signing key secret=demo-secret-value",
    },
    {
        "service_name": "billing-worker",
        "environment": "demo",
        "severity": "warning",
        "message": "Webhook retry queue depth exceeded threshold (250)",
        "stacktrace": None,
    },
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Send synthetic demo events to OmniSentry AI.")
    parser.add_argument("--url", default=os.getenv("OMNISENTRY_API_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--api-key", default=os.getenv("INGESTION_TOKEN", ""))
    args = parser.parse_args()

    headers = {"x-api-key": args.api_key} if args.api_key else {}
    endpoint = f"{args.url.rstrip('/')}/v1/intercept"

    for idx, event in enumerate(SAMPLE_EVENTS, start=1):
        resp = requests.post(endpoint, json=event, headers=headers, timeout=10)
        resp.raise_for_status()
        data = resp.json()
        print(
            f"[{idx}/{len(SAMPLE_EVENTS)}] {data['service_name']} "
            f"severity={data['severity']} occurrences={data['occurrences']} id={data['id']}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
