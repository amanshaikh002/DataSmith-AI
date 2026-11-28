from typing import List, Optional
from pydantic import BaseModel


class OverviewMetrics(BaseModel):
    total_requests: int
    success_count: int
    partial_count: int
    failed_count: int
    success_rate: Optional[float] = None
    partial_failure_rate: Optional[float] = None
    avg_duration_ms: Optional[float] = None
    total_tokens: Optional[int] = None
    avg_tokens_per_request: Optional[float] = None
    rate_limit_errors: int


class StageLatency(BaseModel):
    stage_name: str
    count: int
    avg_ms: float
    min_ms: float
    max_ms: float


class LatencyMetrics(BaseModel):
    avg_ms: Optional[float] = None
    median_ms: Optional[float] = None
    p95_ms: Optional[float] = None
    min_ms: Optional[float] = None
    max_ms: Optional[float] = None
    stages: List[StageLatency]


class ModalityMetric(BaseModel):
    modality: str
    count: int
    success_count: int
    failed_count: int


class WorkflowTypeMetric(BaseModel):
    workflow_type: str
    count: int
    avg_duration_ms: Optional[float] = None


class ToolMetric(BaseModel):
    tool_name: str
    count: int
    success_count: int
    error_count: int
    avg_duration_ms: Optional[float] = None


class WorkflowMetrics(BaseModel):
    by_type: List[WorkflowTypeMetric]
    tools: List[ToolMetric]


class TokenUsageMetrics(BaseModel):
    requests_with_exact_tokens: int
    requests_without_tokens: int
    total_input_tokens: Optional[int] = None
    total_output_tokens: Optional[int] = None
    total_tokens: Optional[int] = None
    avg_input_tokens: Optional[float] = None
    avg_output_tokens: Optional[float] = None
    total_llm_calls: int


class ActivityBucket(BaseModel):
    bucket: str
    total: int
    success: int
    partial: int
    failed: int


class RecentRequestItem(BaseModel):
    request_id_short: str
    timestamp: str
    workflow_type: str
    modality_count: int
    modalities_used: List[str]
    total_duration_ms: Optional[float] = None
    completion_status: str
    total_tokens: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    llm_calls: int
    rate_limit_errors: int


class PerformanceResponse(BaseModel):
    period: str
    overview: OverviewMetrics
    latency: LatencyMetrics
    modalities: List[ModalityMetric]
    workflows: WorkflowMetrics
    token_usage: TokenUsageMetrics
    activity: List[ActivityBucket]
    recent_requests: List[RecentRequestItem]

