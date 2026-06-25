"""
Shared fixtures and utilities for all test cases.
Tests run against the live backend at BASE_URL.
"""
import json
import time
from dataclasses import dataclass, field
from typing import Any

import httpx
import pytest

BASE_URL = "http://localhost:8000/api"
TIMEOUT   = 120.0  # LLM calls can be slow


# ─────────────────────────────────────────────────────────────────────────────
# SSE helpers
# ─────────────────────────────────────────────────────────────────────────────

def parse_sse(text: str) -> list[dict]:
    """Convert raw SSE text into a list of parsed event dicts."""
    events = []
    for line in text.splitlines():
        if line.startswith("data: "):
            try:
                events.append(json.loads(line[6:]))
            except json.JSONDecodeError:
                pass
    return events


def get_events_of_type(events: list[dict], kind: str) -> list[dict]:
    return [e for e in events if e.get("type") == kind]


def tools_executed(events: list[dict]) -> list[str]:
    """Return ordered list of tools that completed (tool_done events)."""
    return [e["tool"] for e in events if e.get("type") == "tool_done"]


def tools_started(events: list[dict]) -> list[str]:
    return [e["tool"] for e in events if e.get("type") == "tool_start"]


def final_response(events: list[dict]) -> str:
    finals = [e.get("content", "") for e in events if e.get("type") == "final"]
    return finals[-1] if finals else ""


def was_clarification_asked(events: list[dict]) -> bool:
    return any(e.get("type") == "followup" for e in events)


def get_extracted_texts(events: list[dict]) -> list[dict]:
    return [e for e in events if e.get("type") == "extracted"]


def get_cost_event(events: list[dict]) -> dict | None:
    costs = [e for e in events if e.get("type") == "cost"]
    return costs[0] if costs else None


# ─────────────────────────────────────────────────────────────────────────────
# HTTP client
# ─────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="session")
def client():
    with httpx.Client(base_url=BASE_URL, timeout=TIMEOUT) as c:
        yield c


def send_chat(
    client: httpx.Client,
    query: str = "",
    files: list[tuple] | None = None,
) -> tuple[list[dict], float]:
    """
    POST /chat with optional files.
    Returns (events, latency_ms).
    files = [(field_name, (filename, bytes, content_type)), ...]
    """
    t0 = time.time()
    data = {"query": query}
    req_files = files or []
    resp = client.post("/chat", data=data, files=req_files)
    resp.raise_for_status()
    latency = (time.time() - t0) * 1000
    events = parse_sse(resp.text)
    return events, latency


# ─────────────────────────────────────────────────────────────────────────────
# Evaluation result
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class EvalResult:
    tc_id: str
    name: str
    passed: bool
    score: float          # 0–100
    max_score: float
    latency_ms: float
    tools_expected: list[str]
    tools_actual: list[str]
    tool_accuracy: float
    checks: dict[str, bool]
    response_preview: str
    failure_reasons: list[str] = field(default_factory=list)

    @property
    def pct(self) -> float:
        return round(self.score / self.max_score * 100, 1) if self.max_score else 0.0
