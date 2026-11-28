import json
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app import telemetry  # noqa: E402
from app.main import app  # noqa: E402
from app.models.performance_schemas import PerformanceResponse  # noqa: E402


@pytest.fixture()
def isolated_db(tmp_path, monkeypatch):
    db_file = tmp_path / "nested" / "telemetry.db"
    monkeypatch.setenv("INFERA_TELEMETRY_DB", str(db_file))
    return db_file


def test_01_db_auto_creation(isolated_db):
    assert not isolated_db.exists()
    telemetry.init_db()
    assert isolated_db.exists()
    conn = sqlite3.connect(str(isolated_db))
    tables = {
        r[0]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()
    }
    conn.close()
    assert {"requests", "stages", "tool_executions"}.issubset(tables)


def test_02_successful_request_telemetry(isolated_db):
    telemetry.record_request(
        request_id="req-success-1",
        completion_status="success",
        total_duration_ms=420.5,
        modalities_used=["text", "pdf"],
        successfully_processed_modalities=["text", "pdf"],
        failed_modalities=[],
        workflow_type="single_modality",
        uploaded_file_count=1,
        llm_provider="groq",
        llm_model="qwen/qwen3.8-27b",
        input_tokens=100,
        output_tokens=50,
        total_tokens=150,
        llm_calls=2,
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["total_requests"] == 1
    assert metrics["overview"]["success_count"] == 1
    assert metrics["overview"]["success_rate"] == 100.0
    assert metrics["recent_requests"][0]["request_id_short"] == "req-succ"


def test_03_failed_request_telemetry(isolated_db):
    telemetry.record_request(
        request_id="req-fail-1",
        completion_status="failed",
        total_duration_ms=110.0,
        modalities_used=["image"],
        successfully_processed_modalities=[],
        failed_modalities=["image"],
        workflow_type="single_modality",
        uploaded_file_count=1,
        error_category="stream_error",
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["failed_count"] == 1
    assert metrics["overview"]["success_rate"] == 0.0
    assert metrics["modalities"][0]["failed_count"] == 1


def test_04_partial_multimodal_failure_telemetry(isolated_db):
    telemetry.record_request(
        request_id="req-partial-1",
        completion_status="partial",
        total_duration_ms=980.0,
        modalities_used=["text", "pdf", "image"],
        successfully_processed_modalities=["text", "pdf"],
        failed_modalities=["image"],
        workflow_type="multimodal_fusion",
        uploaded_file_count=2,
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["partial_count"] == 1
    assert metrics["overview"]["partial_failure_rate"] == 100.0
    mods = {m["modality"]: m for m in metrics["modalities"]}
    assert mods["pdf"]["success_count"] == 1
    assert mods["image"]["failed_count"] == 1


def test_05_stage_duration_measurement(isolated_db):
    telemetry.record_request(
        request_id="req-stages-1",
        completion_status="success",
        total_duration_ms=500.0,
        stage_timings={
            "extract_inputs": {"duration_ms": 120.5, "status": "done"},
            "detect_intent": {"duration_ms": 80.0, "status": "done"},
            "synthesize": {"duration_ms": 210.0, "status": "done"},
            "_tools": [{"tool_name": "summarize", "duration_ms": 90.0, "status": "done"}],
        },
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    stage_map = {s["stage_name"]: s for s in metrics["latency"]["stages"]}
    assert stage_map["extract_inputs"]["avg_ms"] == 120.5
    assert stage_map["synthesize"]["avg_ms"] == 210.0
    assert metrics["workflows"]["tools"][0]["tool_name"] == "summarize"


def test_06_multiple_llm_calls_per_request(isolated_db):
    telemetry.record_request(
        request_id="req-calls-1",
        completion_status="success",
        total_duration_ms=600.0,
        llm_calls=4,
        input_tokens=500,
        output_tokens=200,
        total_tokens=700,
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["token_usage"]["total_llm_calls"] == 4
    assert metrics["recent_requests"][0]["llm_calls"] == 4


def test_07_token_aggregation(isolated_db):
    telemetry.record_request(
        request_id="req-tok-1",
        completion_status="success",
        total_duration_ms=200.0,
        input_tokens=100,
        output_tokens=40,
        total_tokens=140,
        llm_calls=2,
    )
    telemetry.record_request(
        request_id="req-tok-2",
        completion_status="success",
        total_duration_ms=300.0,
        input_tokens=300,
        output_tokens=60,
        total_tokens=360,
        llm_calls=2,
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["total_tokens"] == 500
    assert metrics["overview"]["avg_tokens_per_request"] == 250.0
    assert metrics["token_usage"]["total_input_tokens"] == 400
    assert metrics["token_usage"]["total_output_tokens"] == 100


def test_08_missing_token_usage_is_null_not_zero(isolated_db):
    telemetry.record_request(
        request_id="req-notok-1",
        completion_status="success",
        total_duration_ms=150.0,
        input_tokens=None,
        output_tokens=None,
        total_tokens=None,
        llm_calls=1,
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["total_tokens"] is None
    assert metrics["overview"]["avg_tokens_per_request"] is None
    assert metrics["token_usage"]["requests_with_exact_tokens"] == 0
    assert metrics["token_usage"]["requests_without_tokens"] == 1
    assert metrics["recent_requests"][0]["total_tokens"] is None


def test_09_groq_429_tracking(isolated_db):
    telemetry.record_request(
        request_id="req-429-1",
        completion_status="partial",
        total_duration_ms=1200.0,
        rate_limit_errors=2,
        error_category="rate_limit",
    )
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["rate_limit_errors"] == 2


def test_10_empty_db_response(isolated_db):
    client = TestClient(app)
    resp = client.get("/api/performance")
    assert resp.status_code == 200
    body = resp.json()
    assert body["overview"]["total_requests"] == 0
    assert body["overview"]["success_rate"] is None
    assert body["overview"]["total_tokens"] is None
    assert body["latency"]["avg_ms"] is None


def test_11_date_filtering(isolated_db):
    now = datetime.now(timezone.utc)
    old_ts = (now - timedelta(days=20)).isoformat()
    recent_ts = (now - timedelta(hours=2)).isoformat()

    telemetry.record_request(
        request_id="req-old",
        completion_status="success",
        total_duration_ms=100.0,
        timestamp=old_ts,
    )
    telemetry.record_request(
        request_id="req-recent",
        completion_status="success",
        total_duration_ms=200.0,
        timestamp=recent_ts,
    )

    m_24h = telemetry.get_performance_metrics(period="24h")
    m_30d = telemetry.get_performance_metrics(period="30d")
    assert m_24h["overview"]["total_requests"] == 1
    assert m_30d["overview"]["total_requests"] == 2


def test_12_invalid_date_params(isolated_db):
    client = TestClient(app)
    resp_bad_date = client.get("/api/performance?start_date=not-a-date")
    assert resp_bad_date.status_code == 400

    resp_bad_period = client.get("/api/performance?period=999y")
    assert resp_bad_period.status_code == 400


def test_13_performance_api_response_schema(isolated_db):
    telemetry.record_request(
        request_id="req-schema-1",
        completion_status="success",
        total_duration_ms=333.3,
        input_tokens=50,
        output_tokens=25,
        total_tokens=75,
        llm_calls=1,
    )
    client = TestClient(app)
    resp = client.get("/api/performance")
    assert resp.status_code == 200
    validated = PerformanceResponse(**resp.json())
    assert validated.overview.total_requests == 1


def test_14_concurrent_telemetry_writes(isolated_db):
    errors = []

    def worker(idx: int):
        try:
            telemetry.record_request(
                request_id=f"req-conc-{idx}",
                completion_status="success",
                total_duration_ms=50.0 + idx,
            )
        except Exception as exc:
            errors.append(exc)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(12)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert not errors
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["total_requests"] == 12


def test_15_telemetry_failure_does_not_interrupt_chat(isolated_db):
    def fake_stream(state, stream_mode="values"):
        yield {
            **state,
            "events": [
                {"type": "plan", "steps": ["answer_question"]},
                {"type": "final", "content": "Hello from mocked agent."},
                {"type": "done"},
            ],
        }

    client = TestClient(app)
    with patch("app.api.routes.agent_graph.stream", side_effect=fake_stream), patch(
        "app.api.routes.record_request", side_effect=RuntimeError("disk full")
    ):
        resp = client.post("/api/chat", data={"query": "hello"})

    assert resp.status_code == 200
    assert "Hello from mocked agent." in resp.text
    assert '"type": "done"' in resp.text


def test_16_existing_sse_functionality_unchanged(isolated_db):
    def fake_stream(state, stream_mode="values"):
        yield {
            **state,
            "events": [
                {"type": "plan", "steps": ["answer_question"]},
                {"type": "final", "content": "SSE contract intact."},
                {"type": "done"},
            ],
        }

    client = TestClient(app)
    with patch("app.api.routes.agent_graph.stream", side_effect=fake_stream):
        resp = client.post("/api/chat", data={"query": "test sse"})

    assert resp.status_code == 200
    events = [
        json.loads(line[len("data: "):])
        for line in resp.text.splitlines()
        if line.startswith("data: ")
    ]
    types = [e["type"] for e in events]
    assert types == ["plan", "final", "done"]
    metrics = telemetry.get_performance_metrics(period="7d")
    assert metrics["overview"]["total_requests"] == 1

