from __future__ import annotations

import os

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("OMNISENTRY_API_URL", "http://localhost:8000")
st.set_page_config(page_title="OmniSentry AI", page_icon="🛡️", layout="wide")
st.title("🛡️ OmniSentry AI")
st.caption("Incident triage dashboard · AI suggestions always require human review")

with st.sidebar:
    st.subheader("Connection")
    token = st.text_input("Ingestion API key", type="password", value=os.getenv("INGESTION_TOKEN", ""))
    headers = {"x-api-key": token} if token else {}
    if st.button("Refresh"):
        st.rerun()
    st.divider()
    st.subheader("Quick Demo")
    if st.button("Send synthetic event"):
        sample = {
            "service_name": "checkout",
            "environment": "demo",
            "severity": "critical",
            "message": "Database connection pool exhausted after 5000ms",
            "stacktrace": "TimeoutError: acquire connection from pool 'primary'",
        }
        try:
            sent = requests.post(f"{API_URL}/v1/intercept", json=sample, headers=headers, timeout=5)
            sent.raise_for_status()
            st.success("Synthetic event ingested.")
            st.rerun()
        except requests.RequestException as exc:
            st.error(f"Could not send sample event: {exc}")

try:
    response = requests.get(f"{API_URL}/v1/incidents", headers=headers, timeout=5)
    response.raise_for_status()
    rows = response.json()
except requests.RequestException as exc:
    st.error(f"Cannot reach API at {API_URL}: {exc}")
    st.stop()

col1, col2, col3 = st.columns(3)
col1.metric("Active incidents", len(rows))
col2.metric("Critical", sum(row["severity"] == "critical" for row in rows))
col3.metric("Deduplicated events", sum(max(0, row["occurrences"] - 1) for row in rows))
if rows:
    frame = pd.DataFrame(rows)
    st.bar_chart(frame.groupby(["severity"]).size())
    for row in rows:
        with st.expander(f"{row['severity'].upper()} · {row['service_name']} · {row['occurrences']} occurrence(s)"):
            st.write(row["message"])
            if row.get("stacktrace"):
                st.code(row["stacktrace"])
            if row.get("root_cause"):
                st.markdown(f"**Root cause:** {row['root_cause']}")
            if row.get("remediation"):
                st.markdown(f"**Suggested next step:** {row['remediation']}")
            if st.button("Analyze with AI", key=row["id"]):
                analyzed = requests.post(f"{API_URL}/v1/incidents/{row['id']}/analyze", headers=headers, timeout=30)
                if analyzed.ok:
                    st.success(analyzed.json()["root_cause"])
                    st.rerun()
                else:
                    st.error(analyzed.text)
else:
    st.info("No incidents yet. Send a sample event using the README instructions.")
