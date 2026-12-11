"""
Centralized LLM client, sliding-window rate limiter, and request-level token tracker.
"""
from __future__ import annotations

import contextvars
import logging
import re
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Deque, Dict, List, Optional, Tuple

from langchain_groq import ChatGroq

from .config import settings

log = logging.getLogger(__name__)


def is_rate_limit_error(exc: Exception) -> bool:
    """Detect HTTP 429 / rate_limit_exceeded errors from Groq or Gemini."""
    msg = str(exc).lower()
    return (
        "429" in msg
        or "rate_limit_exceeded" in msg
        or "rate limit" in msg
        or "resourceexhausted" in msg
        or "tokens per minute" in msg
    )


def parse_retry_after_seconds(exc: Exception) -> Optional[float]:
    """Extract retry-after / try-again duration in seconds from provider error text or headers."""
    resp = getattr(exc, "response", None)
    if resp is not None:
        headers = getattr(resp, "headers", None) or {}
        ra = headers.get("retry-after") or headers.get("Retry-After")
        if ra:
            try:
                return float(ra)
            except ValueError:
                pass
        rt = headers.get("x-ratelimit-reset-tokens")
        if rt:
            m = re.match(r"^\s*([\d.]+)\s*(ms|s)\s*$", str(rt))
            if m:
                val = float(m.group(1))
                return val / 1000.0 if m.group(2) == "ms" else val

    msg = str(exc)
    m = re.search(r"try again in\s+([\d.]+)\s*(ms|s)\b", msg, re.IGNORECASE)
    if m:
        val = float(m.group(1))
        return val / 1000.0 if m.group(2).lower() == "ms" else val
    return None


@dataclass
class CallUsage:
    stage: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    exact: bool
    duration_ms: int
    wait_ms: int = 0


@dataclass
class RequestUsageTracker:
    calls: List[CallUsage] = field(default_factory=list)

    def record(self, usage: CallUsage) -> None:
        self.calls.append(usage)

    @property
    def llm_calls(self) -> int:
        return len(self.calls)

    @property
    def tokens_input(self) -> int:
        return sum(c.input_tokens for c in self.calls)

    @property
    def tokens_output(self) -> int:
        return sum(c.output_tokens for c in self.calls)

    @property
    def total_tokens(self) -> int:
        return sum(c.total_tokens for c in self.calls)

    @property
    def exact(self) -> bool:
        return bool(self.calls) and all(c.exact for c in self.calls)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "llm_calls": self.llm_calls,
            "tokens_input": self.tokens_input,
            "tokens_output": self.tokens_output,
            "total_tokens": self.total_tokens,
            "exact": self.exact,
            "calls": [
                {
                    "stage": c.stage,
                    "input_tokens": c.input_tokens,
                    "output_tokens": c.output_tokens,
                    "total_tokens": c.total_tokens,
                    "exact": c.exact,
                    "duration_ms": c.duration_ms,
                    "wait_ms": c.wait_ms,
                }
                for c in self.calls
            ],
        }


_usage_ctx: contextvars.ContextVar[Optional[RequestUsageTracker]] = contextvars.ContextVar(
    "infera_request_usage", default=None
)


def start_request_usage_tracker() -> RequestUsageTracker:
    tracker = RequestUsageTracker()
    _usage_ctx.set(tracker)
    return tracker


def get_request_usage_tracker() -> Optional[RequestUsageTracker]:
    return _usage_ctx.get()


class SlidingWindowRateLimiter:
    """
    Thread-safe 60-second sliding-window rate limiter enforcing RPM, TPM, and Output TPM.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # Each entry: (timestamp, input_tokens, output_tokens)
        self._window: Deque[Tuple[float, int, int]] = deque()

    def _prune(self, now: float) -> None:
        cutoff = now - 60.0
        while self._window and self._window[0][0] < cutoff:
            self._window.popleft()

    def acquire(self, est_input_tokens: int, reserved_output_tokens: int) -> int:
        """Wait if necessary so the call fits within RPM, TPM, and OTPM. Returns wait_ms."""
        if not settings.llm_rate_limit_enabled or settings.use_gemini:
            return 0

        total_waited_ms = 0
        while True:
            with self._lock:
                now = time.monotonic()
                self._prune(now)

                req_count = len(self._window)
                used_in = sum(e[1] for e in self._window)
                used_out = sum(e[2] for e in self._window)
                used_total = used_in + used_out

                over_rpm = req_count >= settings.groq_rpm_limit
                over_tpm = (used_total + est_input_tokens + reserved_output_tokens) > settings.groq_tpm_limit and req_count > 0
                over_otpm = (used_out + reserved_output_tokens) > settings.groq_otpm_limit and req_count > 0

                if not (over_rpm or over_tpm or over_otpm):
                    return total_waited_ms

                oldest_ts = self._window[0][0]
                sleep_s = max(0.05, min(61.0 - (now - oldest_ts), 25.0))

            log.info(
                "Rate limiter pacing call (sleep=%.2fs, rpm=%d/%d, tpm=%d/%d, otpm=%d/%d)",
                sleep_s,
                req_count,
                settings.groq_rpm_limit,
                used_total,
                settings.groq_tpm_limit,
                used_out,
                settings.groq_otpm_limit,
            )
            time.sleep(sleep_s)
            total_waited_ms += round(sleep_s * 1000)

    def record(self, input_tokens: int, output_tokens: int) -> None:
        with self._lock:
            now = time.monotonic()
            self._prune(now)
            self._window.append((now, max(0, input_tokens), max(0, output_tokens)))


rate_limiter = SlidingWindowRateLimiter()


def build_llm(max_tokens: int | None = None):
    """Build ChatGoogleGenerativeAI or ChatGroq with an explicit safe output-token cap."""
    limit = max_tokens or settings.llm_task_max_tokens
    if not settings.use_gemini:
        # Never request more output tokens than the enforced OTPM ceiling
        limit = min(limit, max(settings.groq_otpm_limit - 50, 100))

    if settings.use_gemini:
        from langchain_google_genai import ChatGoogleGenerativeAI

        return ChatGoogleGenerativeAI(
            model=settings.gemini_model,
            google_api_key=settings.gemini_api_key,
            temperature=0.2,
            max_output_tokens=limit,
        )
    return ChatGroq(
        model=settings.groq_model,
        groq_api_key=settings.groq_api_key,
        temperature=0.2,
        max_tokens=limit,
    )


def _extract_usage(response: Any) -> Tuple[int, int, int, bool]:
    """Extract actual token counts from LangChain AIMessage without inventing values."""
    um = getattr(response, "usage_metadata", None) or {}
    if um and ("input_tokens" in um or "output_tokens" in um):
        inp = int(um.get("input_tokens", 0) or 0)
        out = int(um.get("output_tokens", 0) or 0)
        tot = int(um.get("total_tokens", inp + out) or (inp + out))
        return inp, out, tot, True

    rm = getattr(response, "response_metadata", None) or {}
    tu = rm.get("token_usage") or {}
    if tu and ("prompt_tokens" in tu or "completion_tokens" in tu):
        inp = int(tu.get("prompt_tokens", 0) or 0)
        out = int(tu.get("completion_tokens", 0) or 0)
        tot = int(tu.get("total_tokens", inp + out) or (inp + out))
        return inp, out, tot, True

    return 0, 0, 0, False


def invoke_llm(messages: list, max_tokens: int | None = None, stage: str = "llm") -> Any:
    """
    Invoke the configured LLM with rate-limit pacing, exact token tracking,
    and safe retry-after handling (never retrying oversized requests unchanged).
    Records LLM_CALL_* trace events.
    """
    from .tracing import get_trace_context
    from .tracing.instrumentation import ExecutionTimer
    
    limit = max_tokens or settings.llm_task_max_tokens
    if not settings.use_gemini:
        limit = min(limit, max(settings.groq_otpm_limit - 50, 100))

    est_chars = sum(len(getattr(m, "content", "") or "") for m in messages)
    est_in = max(est_chars // 4, 20)

    wait_ms = rate_limiter.acquire(est_input_tokens=est_in, reserved_output_tokens=limit)
    
    # Initialize tracing
    trace_ctx = get_trace_context()
    provider = settings.gemini_model.split("/")[0] if settings.use_gemini else "groq"
    model = settings.gemini_model if settings.use_gemini else settings.groq_model
    
    # Log LLM_CALL_STARTED
    if trace_ctx:
        from .tracing import get_event_logger
        logger = get_event_logger()
        if logger:
            import datetime
            logger.log_llm_call_started(
                provider=provider,
                model=model,
                metadata={
                    "stage": stage,
                    "estimated_input_tokens": est_in,
                    "max_output_tokens": limit,
                    "wait_ms": wait_ms,
                },
            )
    
    with ExecutionTimer("llm_call") as timer:
        llm = build_llm(max_tokens=limit)
        try:
            response = llm.invoke(messages)
            duration_ms = timer.duration_ms
            
            # Extract usage
            inp, out, tot, exact = _extract_usage(response)
            if exact:
                rate_limiter.record(inp, out)
            else:
                rate_limiter.record(est_in, min(limit, 200))
            
            # Log LLM_CALL_COMPLETED
            if trace_ctx:
                from .tracing import get_event_logger
                logger = get_event_logger()
                if logger:
                    logger.log_llm_call_completed(
                        provider=provider,
                        model=model,
                        duration_ms=duration_ms,
                        input_tokens=inp,
                        output_tokens=out,
                        metadata={
                            "stage": stage,
                            "tokens_exact": exact,
                            "wait_ms": wait_ms,
                        },
                    )
            
            # Record to request tracker
            tracker = get_request_usage_tracker()
            if tracker is not None:
                tracker.record(
                    CallUsage(
                        stage=stage,
                        input_tokens=inp,
                        output_tokens=out,
                        total_tokens=tot,
                        exact=exact,
                        duration_ms=duration_ms,
                        wait_ms=wait_ms,
                    )
                )
            
            return response
        
        except Exception as exc:
            duration_ms = timer.duration_ms
            
            # Log LLM_CALL_FAILED or retry
            is_rate_limit = is_rate_limit_error(exc)
            
            if is_rate_limit:
                retry_after = parse_retry_after_seconds(exc)
                reduced_limit = min(limit, 350)
                if retry_after is not None and retry_after <= 15.0 and reduced_limit < limit:
                    # Log the failed attempt
                    if trace_ctx:
                        from .tracing import get_event_logger
                        logger = get_event_logger()
                        if logger:
                            logger.log_llm_call_failed(
                                provider=provider,
                                model=model,
                                duration_ms=duration_ms,
                                error_message=f"Rate limited (429); retrying with reduced tokens after {retry_after}s",
                                metadata={
                                    "stage": stage,
                                    "retry_after_seconds": retry_after,
                                    "wait_ms": wait_ms,
                                },
                            )
                    
                    # Retry with reduced limit
                    log.warning(
                        "HTTP 429 at stage=%s; sleeping %.2fs and retrying with reduced max_tokens=%d",
                        stage,
                        retry_after,
                        reduced_limit,
                    )
                    time.sleep(retry_after + 0.25)
                    wait_ms_retry = round((retry_after + 0.25) * 1000)
                    
                    # Retry invoke
                    with ExecutionTimer("llm_call_retry") as timer_retry:
                        llm_retry = build_llm(max_tokens=reduced_limit)
                        response_retry = llm_retry.invoke(messages)
                        duration_ms_retry = timer_retry.duration_ms
                    
                    # Extract usage from retry
                    inp_retry, out_retry, tot_retry, exact_retry = _extract_usage(response_retry)
                    if exact_retry:
                        rate_limiter.record(inp_retry, out_retry)
                    else:
                        rate_limiter.record(est_in, min(reduced_limit, 200))
                    
                    # Log successful retry
                    if trace_ctx:
                        from .tracing import get_event_logger
                        logger = get_event_logger()
                        if logger:
                            logger.log_llm_call_completed(
                                provider=provider,
                                model=model,
                                duration_ms=duration_ms_retry,
                                input_tokens=inp_retry,
                                output_tokens=out_retry,
                                metadata={
                                    "stage": stage,
                                    "tokens_exact": exact_retry,
                                    "retry_after_seconds": retry_after,
                                    "total_wait_ms": wait_ms + wait_ms_retry,
                                    "retry_attempt": 1,
                                },
                            )
                    
                    # Record retry to tracker
                    tracker = get_request_usage_tracker()
                    if tracker is not None:
                        tracker.record(
                            CallUsage(
                                stage=stage,
                                input_tokens=inp_retry,
                                output_tokens=out_retry,
                                total_tokens=tot_retry,
                                exact=exact_retry,
                                duration_ms=duration_ms_retry,
                                wait_ms=wait_ms + wait_ms_retry,
                            )
                        )
                    
                    return response_retry
                else:
                    # Unrecoverable rate limit error
                    if trace_ctx:
                        from .tracing import get_event_logger
                        logger = get_event_logger()
                        if logger:
                            logger.log_llm_call_failed(
                                provider=provider,
                                model=model,
                                duration_ms=duration_ms,
                                error_message=str(exc),
                                metadata={
                                    "stage": stage,
                                    "retry_after_seconds": retry_after,
                                    "wait_ms": wait_ms,
                                    "unrecoverable": True,
                                },
                            )
                    raise
            else:
                # Non-rate-limit error
                if trace_ctx:
                    from .tracing import get_event_logger
                    logger = get_event_logger()
                    if logger:
                        logger.log_llm_call_failed(
                            provider=provider,
                            model=model,
                            duration_ms=duration_ms,
                            error_message=str(exc),
                            metadata={
                                "stage": stage,
                                "wait_ms": wait_ms,
                                "error_type": type(exc).__name__,
                            },
                        )
                raise
