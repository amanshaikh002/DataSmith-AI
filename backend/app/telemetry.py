"""
SQLite-backed operational telemetry for INFERA AI.
Stores only anonymized operational metadata — never prompts, extracted content,
OCR text, transcripts, filenames, or secrets.
"""
from __future__ import annotations

import json
import logging
import math
import os
import sqlite3
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

log = logging.getLogger(__name__)

_DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "telemetry.db"
_DB_LOCK = threading.Lock()


def get_db_path(db_path: Optional[str | Path] = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    env_path = os.environ.get("INFERA_TELEMETRY_DB")
    if env_path:
        return Path(env_path)
    return _DEFAULT_DB_PATH


def _connect(db_path: Optional[str | Path] = None) -> sqlite3.Connection:
    path = get_db_path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), check_same_thread=False, timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    return conn


def init_db(db_path: Optional[str | Path] = None) -> None:
    """Create telemetry tables if they do not exist."""
    try:
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                conn.executescript(
                    """
                    CREATE TABLE IF NOT EXISTS requests (
                        request_id TEXT PRIMARY KEY,
                        timestamp TEXT NOT NULL,
                        completion_status TEXT NOT NULL,
                        total_duration_ms REAL,
                        input_processing_duration_ms REAL,
                        rag_indexing_duration_ms REAL,
                        rag_retrieval_duration_ms REAL,
                        intent_detection_duration_ms REAL,
                        tool_execution_duration_ms REAL,
                        fusion_duration_ms REAL,
                        synthesis_duration_ms REAL,
                        modalities_used TEXT,
                        successfully_processed_modalities TEXT,
                        failed_modalities TEXT,
                        workflow_type TEXT,
                        uploaded_file_count INTEGER DEFAULT 0,
                        llm_provider TEXT,
                        llm_model TEXT,
                        input_tokens INTEGER,
                        output_tokens INTEGER,
                        total_tokens INTEGER,
                        llm_calls INTEGER DEFAULT 0,
                        rate_limit_errors INTEGER DEFAULT 0,
                        error_category TEXT
                    );

                    CREATE TABLE IF NOT EXISTS stages (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        request_id TEXT NOT NULL,
                        stage_name TEXT NOT NULL,
                        start_timestamp TEXT,
                        end_timestamp TEXT,
                        duration_ms REAL,
                        status TEXT,
                        error_category TEXT
                    );

                    CREATE TABLE IF NOT EXISTS tool_executions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        request_id TEXT NOT NULL,
                        tool_name TEXT NOT NULL,
                        duration_ms REAL,
                        status TEXT
                    );

                    CREATE TABLE IF NOT EXISTS installations (
                        installation_id TEXT PRIMARY KEY,
                        first_seen TEXT NOT NULL,
                        last_seen TEXT NOT NULL,
                        total_traces INTEGER DEFAULT 0
                    );

                    CREATE TABLE IF NOT EXISTS traces (
                        trace_id TEXT PRIMARY KEY,
                        installation_id TEXT NOT NULL,
                        conversation_id TEXT,
                        request_id TEXT,
                        query_summary TEXT,
                        execution_status TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT,
                        total_duration_ms REAL,
                        model_used TEXT,
                        input_tokens INTEGER,
                        output_tokens INTEGER,
                        total_tokens INTEGER,
                        total_steps INTEGER,
                        node_count INTEGER,
                        task_count INTEGER,
                        llm_call_count INTEGER,
                        tool_call_count INTEGER,
                        FOREIGN KEY (installation_id) REFERENCES installations(installation_id)
                    );

                    CREATE TABLE IF NOT EXISTS execution_events (
                        event_id TEXT PRIMARY KEY,
                        trace_id TEXT NOT NULL,
                        event_type TEXT NOT NULL,
                        component_name TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        duration_ms REAL,
                        status TEXT,
                        metadata TEXT,
                        error_message TEXT,
                        FOREIGN KEY (trace_id) REFERENCES traces(trace_id)
                    );

                    CREATE TABLE IF NOT EXISTS node_executions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        trace_id TEXT NOT NULL,
                        node_name TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT,
                        duration_ms REAL,
                        status TEXT,
                        input_summary TEXT,
                        output_summary TEXT,
                        FOREIGN KEY (trace_id) REFERENCES traces(trace_id)
                    );

                    CREATE TABLE IF NOT EXISTS llm_calls (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        trace_id TEXT NOT NULL,
                        provider TEXT NOT NULL,
                        model TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT,
                        duration_ms REAL,
                        input_tokens INTEGER,
                        output_tokens INTEGER,
                        total_tokens INTEGER,
                        status TEXT,
                        fallback_attempted INTEGER DEFAULT 0,
                        error_message TEXT,
                        FOREIGN KEY (trace_id) REFERENCES traces(trace_id)
                    );

                    CREATE TABLE IF NOT EXISTS task_executions (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        trace_id TEXT NOT NULL,
                        task_id TEXT NOT NULL,
                        task_name TEXT NOT NULL,
                        start_time TEXT NOT NULL,
                        end_time TEXT,
                        duration_ms REAL,
                        status TEXT,
                        dependencies TEXT,
                        result_summary TEXT,
                        error_message TEXT,
                        FOREIGN KEY (trace_id) REFERENCES traces(trace_id)
                    );

                    CREATE INDEX IF NOT EXISTS idx_requests_timestamp ON requests(timestamp);
                    CREATE INDEX IF NOT EXISTS idx_stages_request_id ON stages(request_id);
                    CREATE INDEX IF NOT EXISTS idx_tools_request_id ON tool_executions(request_id);
                    CREATE INDEX IF NOT EXISTS idx_traces_installation_id ON traces(installation_id);
                    CREATE INDEX IF NOT EXISTS idx_traces_conversation_id ON traces(conversation_id);
                    CREATE INDEX IF NOT EXISTS idx_traces_start_time ON traces(start_time);
                    CREATE INDEX IF NOT EXISTS idx_events_trace_id ON execution_events(trace_id);
                    CREATE INDEX IF NOT EXISTS idx_events_timestamp ON execution_events(timestamp);
                    CREATE INDEX IF NOT EXISTS idx_node_execs_trace_id ON node_executions(trace_id);
                    CREATE INDEX IF NOT EXISTS idx_llm_calls_trace_id ON llm_calls(trace_id);
                    CREATE INDEX IF NOT EXISTS idx_task_execs_trace_id ON task_executions(trace_id);
                    """
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry init_db failed (non-fatal): %s", exc)


def record_stage(
    request_id: str,
    stage_name: str,
    duration_ms: Optional[float],
    status: str = "done",
    start_timestamp: Optional[str] = None,
    end_timestamp: Optional[str] = None,
    error_category: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> None:
    """Persist a single pipeline stage execution record without raising."""
    try:
        init_db(db_path)
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                conn.execute(
                    """
                    INSERT INTO stages (
                        request_id, stage_name, start_timestamp, end_timestamp,
                        duration_ms, status, error_category
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request_id,
                        stage_name,
                        start_timestamp,
                        end_timestamp,
                        duration_ms,
                        status,
                        error_category,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry record_stage failed (non-fatal): %s", exc)


def record_tool(
    request_id: str,
    tool_name: str,
    duration_ms: Optional[float],
    status: str = "done",
    db_path: Optional[str | Path] = None,
) -> None:
    """Persist a single tool execution record without raising."""
    try:
        init_db(db_path)
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                conn.execute(
                    """
                    INSERT INTO tool_executions (request_id, tool_name, duration_ms, status)
                    VALUES (?, ?, ?, ?)
                    """,
                    (request_id, tool_name, duration_ms, status),
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry record_tool failed (non-fatal): %s", exc)


def record_request(
    *,
    request_id: str,
    completion_status: str,
    total_duration_ms: Optional[float],
    stage_timings: Optional[Dict[str, Any]] = None,
    modalities_used: Optional[List[str]] = None,
    successfully_processed_modalities: Optional[List[str]] = None,
    failed_modalities: Optional[List[str]] = None,
    workflow_type: str = "text_only",
    uploaded_file_count: int = 0,
    llm_provider: Optional[str] = None,
    llm_model: Optional[str] = None,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    total_tokens: Optional[int] = None,
    llm_calls: int = 0,
    rate_limit_errors: int = 0,
    error_category: Optional[str] = None,
    timestamp: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> None:
    """
    Persist request-level telemetry, plus any stage and tool timings in one transaction.
    Never raises — telemetry failures must not interrupt chat responses.
    """
    try:
        init_db(db_path)
        ts = timestamp or datetime.now(timezone.utc).isoformat()
        timings = stage_timings or {}

        def _stage_dur(name: str) -> Optional[float]:
            entry = timings.get(name)
            if isinstance(entry, dict) and entry.get("duration_ms") is not None:
                return float(entry["duration_ms"])
            return None

        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO requests (
                        request_id, timestamp, completion_status, total_duration_ms,
                        input_processing_duration_ms, rag_indexing_duration_ms,
                        rag_retrieval_duration_ms, intent_detection_duration_ms,
                        tool_execution_duration_ms, fusion_duration_ms, synthesis_duration_ms,
                        modalities_used, successfully_processed_modalities, failed_modalities,
                        workflow_type, uploaded_file_count, llm_provider, llm_model,
                        input_tokens, output_tokens, total_tokens, llm_calls,
                        rate_limit_errors, error_category
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        request_id,
                        ts,
                        completion_status,
                        total_duration_ms,
                        _stage_dur("extract_inputs"),
                        _stage_dur("build_rag_index"),
                        _stage_dur("rag_retrieve"),
                        _stage_dur("detect_intent"),
                        _stage_dur("execute_tools"),
                        _stage_dur("fuse_modalities"),
                        _stage_dur("synthesize"),
                        json.dumps(modalities_used or []),
                        json.dumps(successfully_processed_modalities or []),
                        json.dumps(failed_modalities or []),
                        workflow_type,
                        uploaded_file_count,
                        llm_provider,
                        llm_model,
                        input_tokens,
                        output_tokens,
                        total_tokens,
                        llm_calls,
                        rate_limit_errors,
                        error_category,
                    ),
                )

                for stage_name, info in timings.items():
                    if stage_name.startswith("_") or not isinstance(info, dict):
                        continue
                    conn.execute(
                        """
                        INSERT INTO stages (
                            request_id, stage_name, start_timestamp, end_timestamp,
                            duration_ms, status, error_category
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            request_id,
                            stage_name,
                            info.get("start_timestamp"),
                            info.get("end_timestamp"),
                            info.get("duration_ms"),
                            info.get("status", "done"),
                            info.get("error_category"),
                        ),
                    )

                for tool_info in timings.get("_tools", []):
                    if not isinstance(tool_info, dict):
                        continue
                    conn.execute(
                        """
                        INSERT INTO tool_executions (request_id, tool_name, duration_ms, status)
                        VALUES (?, ?, ?, ?)
                        """,
                        (
                            request_id,
                            tool_info.get("tool_name", "unknown"),
                            tool_info.get("duration_ms"),
                            tool_info.get("status", "done"),
                        ),
                    )

                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry record_request failed (non-fatal): %s", exc)


def _parse_iso_dt(value: str, end_of_day_if_date: bool = False) -> datetime:
    """Parse ISO-8601 date or datetime string into UTC-aware datetime."""
    v = value.strip()
    is_date_only = len(v) == 10 and v[4] == "-" and v[7] == "-"
    if v.endswith("Z"):
        v = v[:-1] + "+00:00"
    dt = datetime.fromisoformat(v)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    else:
        dt = dt.astimezone(timezone.utc)
    if is_date_only and end_of_day_if_date:
        dt = dt + timedelta(days=1) - timedelta(microseconds=1)
    return dt


def _percentile(sorted_vals: List[float], p: float) -> Optional[float]:
    if not sorted_vals:
        return None
    if len(sorted_vals) == 1:
        return round(sorted_vals[0], 2)
    idx = (len(sorted_vals) - 1) * (p / 100.0)
    lo = math.floor(idx)
    hi = math.ceil(idx)
    if lo == hi:
        return round(sorted_vals[lo], 2)
    frac = idx - lo
    return round(sorted_vals[lo] * (1.0 - frac) + sorted_vals[hi] * frac, 2)


def _resolve_date_range(
    start_date: Optional[str],
    end_date: Optional[str],
    period: Optional[str],
) -> Tuple[Optional[str], Optional[str], str]:
    now = datetime.now(timezone.utc)
    resolved_period = (period or "7d").lower()
    if resolved_period not in {"24h", "7d", "30d", "all"}:
        raise ValueError(f"Invalid period '{period}'. Expected one of: 24h, 7d, 30d, all.")

    start_iso: Optional[str] = None
    end_iso: Optional[str] = None

    if start_date:
        try:
            start_iso = _parse_iso_dt(start_date, end_of_day_if_date=False).isoformat()
        except ValueError as exc:
            raise ValueError(f"Invalid start_date '{start_date}': {exc}") from exc
    if end_date:
        try:
            end_iso = _parse_iso_dt(end_date, end_of_day_if_date=True).isoformat()
        except ValueError as exc:
            raise ValueError(f"Invalid end_date '{end_date}': {exc}") from exc

    if start_iso and end_iso and start_iso > end_iso:
        raise ValueError("start_date must be earlier than or equal to end_date.")

    if not start_iso and not end_iso and resolved_period != "all":
        delta = {
            "24h": timedelta(hours=24),
            "7d": timedelta(days=7),
            "30d": timedelta(days=30),
        }[resolved_period]
        start_iso = (now - delta).isoformat()

    return start_iso, end_iso, resolved_period


def get_performance_metrics(
    *,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    period: Optional[str] = "7d",
    limit: int = 25,
    db_path: Optional[str | Path] = None,
) -> Dict[str, Any]:
    """Query SQLite telemetry and return aggregated performance analytics."""
    init_db(db_path)
    start_iso, end_iso, resolved_period = _resolve_date_range(start_date, end_date, period)
    limit = max(1, min(int(limit), 200))

    where_clauses: List[str] = []
    params: List[Any] = []
    if start_iso:
        where_clauses.append("timestamp >= ?")
        params.append(start_iso)
    if end_iso:
        where_clauses.append("timestamp <= ?")
        params.append(end_iso)

    where_sql = ("WHERE " + " AND ".join(where_clauses)) if where_clauses else ""

    with _DB_LOCK:
        conn = _connect(db_path)
        try:
            rows = conn.execute(
                f"SELECT * FROM requests {where_sql} ORDER BY timestamp DESC",
                params,
            ).fetchall()

            request_ids = [r["request_id"] for r in rows]
            stage_rows: List[sqlite3.Row] = []
            tool_rows: List[sqlite3.Row] = []
            if request_ids:
                placeholders = ",".join("?" for _ in request_ids)
                stage_rows = conn.execute(
                    f"SELECT * FROM stages WHERE request_id IN ({placeholders})",
                    request_ids,
                ).fetchall()
                tool_rows = conn.execute(
                    f"SELECT * FROM tool_executions WHERE request_id IN ({placeholders})",
                    request_ids,
                ).fetchall()
        finally:
            conn.close()

    total_requests = len(rows)
    success_count = sum(1 for r in rows if r["completion_status"] == "success")
    partial_count = sum(1 for r in rows if r["completion_status"] == "partial")
    failed_count = sum(1 for r in rows if r["completion_status"] in ("failed", "error"))

    durations = sorted(
        float(r["total_duration_ms"])
        for r in rows
        if r["total_duration_ms"] is not None
    )

    exact_token_rows = [
        r for r in rows
        if r["total_tokens"] is not None
    ]
    total_tokens_sum = (
        sum(int(r["total_tokens"]) for r in exact_token_rows)
        if exact_token_rows
        else None
    )
    total_input_sum = (
        sum(int(r["input_tokens"]) for r in exact_token_rows if r["input_tokens"] is not None)
        if exact_token_rows
        else None
    )
    total_output_sum = (
        sum(int(r["output_tokens"]) for r in exact_token_rows if r["output_tokens"] is not None)
        if exact_token_rows
        else None
    )

    total_rate_limit_errors = sum(int(r["rate_limit_errors"] or 0) for r in rows)
    total_llm_calls = sum(int(r["llm_calls"] or 0) for r in rows)

    overview = {
        "total_requests": total_requests,
        "success_count": success_count,
        "partial_count": partial_count,
        "failed_count": failed_count,
        "success_rate": round((success_count / total_requests) * 100.0, 2) if total_requests else None,
        "partial_failure_rate": round((partial_count / total_requests) * 100.0, 2) if total_requests else None,
        "avg_duration_ms": round(sum(durations) / len(durations), 2) if durations else None,
        "total_tokens": total_tokens_sum,
        "avg_tokens_per_request": (
            round(total_tokens_sum / len(exact_token_rows), 2)
            if total_tokens_sum is not None and exact_token_rows
            else None
        ),
        "rate_limit_errors": total_rate_limit_errors,
    }

    # Stage latency breakdown
    stage_groups: Dict[str, List[float]] = {}
    for sr in stage_rows:
        if sr["duration_ms"] is None:
            continue
        stage_groups.setdefault(sr["stage_name"], []).append(float(sr["duration_ms"]))

    stage_stats = [
        {
            "stage_name": name,
            "count": len(vals),
            "avg_ms": round(sum(vals) / len(vals), 2),
            "min_ms": round(min(vals), 2),
            "max_ms": round(max(vals), 2),
        }
        for name, vals in stage_groups.items()
    ]

    latency = {
        "avg_ms": round(sum(durations) / len(durations), 2) if durations else None,
        "median_ms": _percentile(durations, 50.0),
        "p95_ms": _percentile(durations, 95.0),
        "min_ms": round(durations[0], 2) if durations else None,
        "max_ms": round(durations[-1], 2) if durations else None,
        "stages": stage_stats,
    }

    # Modality distribution
    mod_stats: Dict[str, Dict[str, int]] = {}
    for r in rows:
        used = json.loads(r["modalities_used"] or "[]")
        succeeded = set(json.loads(r["successfully_processed_modalities"] or "[]"))
        failed = set(json.loads(r["failed_modalities"] or "[]"))
        for mod in used:
            entry = mod_stats.setdefault(mod, {"count": 0, "success_count": 0, "failed_count": 0})
            entry["count"] += 1
            if mod in failed:
                entry["failed_count"] += 1
            elif mod in succeeded or r["completion_status"] == "success":
                entry["success_count"] += 1

    modalities = [
        {"modality": mod, **counts}
        for mod, counts in sorted(mod_stats.items(), key=lambda item: item[1]["count"], reverse=True)
    ]

    # Workflow analytics
    wf_groups: Dict[str, List[Optional[float]]] = {}
    for r in rows:
        wf = r["workflow_type"] or "unknown"
        wf_groups.setdefault(wf, []).append(
            float(r["total_duration_ms"]) if r["total_duration_ms"] is not None else None
        )

    by_type = []
    for wf, durs in sorted(wf_groups.items(), key=lambda item: len(item[1]), reverse=True):
        valid_durs = [d for d in durs if d is not None]
        by_type.append(
            {
                "workflow_type": wf,
                "count": len(durs),
                "avg_duration_ms": round(sum(valid_durs) / len(valid_durs), 2) if valid_durs else None,
            }
        )

    tool_groups: Dict[str, Dict[str, Any]] = {}
    for tr in tool_rows:
        tname = tr["tool_name"]
        entry = tool_groups.setdefault(
            tname, {"count": 0, "success_count": 0, "error_count": 0, "durations": []}
        )
        entry["count"] += 1
        if tr["status"] == "error":
            entry["error_count"] += 1
        else:
            entry["success_count"] += 1
        if tr["duration_ms"] is not None:
            entry["durations"].append(float(tr["duration_ms"]))

    tools_list = []
    for tname, info in sorted(tool_groups.items(), key=lambda item: item[1]["count"], reverse=True):
        durs = info["durations"]
        tools_list.append(
            {
                "tool_name": tname,
                "count": info["count"],
                "success_count": info["success_count"],
                "error_count": info["error_count"],
                "avg_duration_ms": round(sum(durs) / len(durs), 2) if durs else None,
            }
        )

    workflows = {"by_type": by_type, "tools": tools_list}

    token_usage = {
        "requests_with_exact_tokens": len(exact_token_rows),
        "requests_without_tokens": total_requests - len(exact_token_rows),
        "total_input_tokens": total_input_sum,
        "total_output_tokens": total_output_sum,
        "total_tokens": total_tokens_sum,
        "avg_input_tokens": (
            round(total_input_sum / len(exact_token_rows), 2)
            if total_input_sum is not None and exact_token_rows
            else None
        ),
        "avg_output_tokens": (
            round(total_output_sum / len(exact_token_rows), 2)
            if total_output_sum is not None and exact_token_rows
            else None
        ),
        "total_llm_calls": total_llm_calls,
    }

    # Activity buckets (hourly for 24h, daily otherwise)
    bucket_fmt = "%Y-%m-%d %H:00" if resolved_period == "24h" else "%Y-%m-%d"
    buckets: Dict[str, Dict[str, int]] = {}
    for r in reversed(rows):
        try:
            dt = _parse_iso_dt(r["timestamp"])
            label = dt.strftime(bucket_fmt)
        except Exception:
            label = str(r["timestamp"])[:10]
        b = buckets.setdefault(label, {"total": 0, "success": 0, "partial": 0, "failed": 0})
        b["total"] += 1
        st = r["completion_status"]
        if st == "success":
            b["success"] += 1
        elif st == "partial":
            b["partial"] += 1
        else:
            b["failed"] += 1

    activity = [{"bucket": k, **v} for k, v in sorted(buckets.items())]

    recent_requests = []
    for r in rows[:limit]:
        used = json.loads(r["modalities_used"] or "[]")
        recent_requests.append(
            {
                "request_id_short": str(r["request_id"])[:8],
                "timestamp": r["timestamp"],
                "workflow_type": r["workflow_type"] or "unknown",
                "modality_count": len(used),
                "modalities_used": used,
                "total_duration_ms": r["total_duration_ms"],
                "completion_status": r["completion_status"],
                "total_tokens": r["total_tokens"],
                "input_tokens": r["input_tokens"],
                "output_tokens": r["output_tokens"],
                "llm_calls": int(r["llm_calls"] or 0),
                "rate_limit_errors": int(r["rate_limit_errors"] or 0),
            }
        )

    return {
        "period": resolved_period,
        "overview": overview,
        "latency": latency,
        "modalities": modalities,
        "workflows": workflows,
        "token_usage": token_usage,
        "activity": activity,
        "recent_requests": recent_requests,
    }


def record_trace(
    *,
    trace_id: str,
    installation_id: str,
    conversation_id: Optional[str] = None,
    request_id: Optional[str] = None,
    query_summary: Optional[str] = None,
    execution_status: str = "in_progress",
    model_used: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> None:
    """
    Create a new trace record in the database.
    Non-raising to prevent telemetry failures from interrupting execution.
    """
    try:
        init_db(db_path)
        ts = datetime.now(timezone.utc).isoformat()
        
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                # Ensure installation record exists
                conn.execute(
                    """
                    INSERT OR IGNORE INTO installations (installation_id, first_seen, last_seen, total_traces)
                    VALUES (?, ?, ?, 0)
                    """,
                    (installation_id, ts, ts),
                )
                
                # Create trace record
                conn.execute(
                    """
                    INSERT OR REPLACE INTO traces (
                        trace_id, installation_id, conversation_id, request_id,
                        query_summary, execution_status, start_time, model_used
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        trace_id,
                        installation_id,
                        conversation_id,
                        request_id,
                        query_summary,
                        execution_status,
                        ts,
                        model_used,
                    ),
                )
                
                # Increment installation trace count
                conn.execute(
                    "UPDATE installations SET last_seen = ?, total_traces = total_traces + 1 WHERE installation_id = ?",
                    (ts, installation_id),
                )
                
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry record_trace failed (non-fatal): %s", exc)


def record_execution_event(
    *,
    event_id: str,
    trace_id: str,
    event_type: str,
    component_name: str,
    timestamp: str,
    duration_ms: Optional[float] = None,
    status: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    error_message: Optional[str] = None,
    db_path: Optional[str | Path] = None,
) -> None:
    """
    Record a single execution event in the database.
    Non-raising to prevent telemetry failures from interrupting execution.
    """
    try:
        init_db(db_path)
        
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                metadata_json = json.dumps(metadata) if metadata else None
                conn.execute(
                    """
                    INSERT INTO execution_events (
                        event_id, trace_id, event_type, component_name,
                        timestamp, duration_ms, status, metadata, error_message
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        event_id,
                        trace_id,
                        event_type,
                        component_name,
                        timestamp,
                        duration_ms,
                        status,
                        metadata_json,
                        error_message,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry record_execution_event failed (non-fatal): %s", exc)


def complete_trace(
    *,
    trace_id: str,
    execution_status: str = "success",
    total_duration_ms: Optional[float] = None,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    total_tokens: Optional[int] = None,
    model_used: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    db_path: Optional[str | Path] = None,
) -> None:
    """
    Complete a trace record with final status and metrics.
    Non-raising to prevent telemetry failures from interrupting execution.
    """
    try:
        init_db(db_path)
        end_time = datetime.now(timezone.utc).isoformat()
        
        with _DB_LOCK:
            conn = _connect(db_path)
            try:
                meta = metadata or {}
                conn.execute(
                    """
                    UPDATE traces
                    SET execution_status = ?, end_time = ?, total_duration_ms = ?,
                        input_tokens = ?, output_tokens = ?, total_tokens = ?,
                        model_used = ?,
                        node_count = ?, task_count = ?, llm_call_count = ?, tool_call_count = ?
                    WHERE trace_id = ?
                    """,
                    (
                        execution_status,
                        end_time,
                        total_duration_ms,
                        input_tokens,
                        output_tokens,
                        total_tokens,
                        model_used,
                        meta.get("node_count"),
                        meta.get("task_count"),
                        meta.get("llm_call_count"),
                        meta.get("tool_call_count"),
                        trace_id,
                    ),
                )
                conn.commit()
            finally:
                conn.close()
    except Exception as exc:
        log.warning("Telemetry complete_trace failed (non-fatal): %s", exc)

