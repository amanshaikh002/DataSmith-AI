"""
Intelligent task planner that decomposes complex requests into execution plans.
"""
import json
import time
import uuid
from typing import Dict, List, Optional, Any

from langchain_core.messages import HumanMessage, SystemMessage

from ..llm_client import invoke_llm, is_rate_limit_error
from ..config import settings
from .schemas import (
    Task, TaskPlan, TaskType, ExecutionStatus, PlanRequest, PlanResponse
)


PLANNING_SYSTEM_PROMPT = """You are an intelligent task planner for a multimodal AI agent.

Your role is to analyze user requests and determine if they require task decomposition.

For SIMPLE requests:
- Single document summarization: "Summarize this PDF"
- Direct Q&A: "What is machine learning?"
- Single file analysis: "Analyze this code"
- Single sentiment analysis: "What is the sentiment of this text?"
Return: {"should_decompose": false, "reasoning": "Single-step operation"}

For COMPLEX requests requiring decomposition:
- Multi-document analysis: "Compare these two documents"
- Multi-modal processing: "Analyze the PDF and extract text from both images"
- Cross-document comparison: "Find contradictions between three research papers"
- Multi-step reasoning: "Extract from PDF, compare with uploaded image, then summarize findings"
- Dependent operations: "Analyze document A, then use findings to answer questions about document B"

When decomposing, generate tasks with:
1. Clear task IDs (task_1, task_2, etc.)
2. Appropriate task types (extraction, comparison, synthesis, etc.)
3. Dependencies between tasks (task_3 depends on [task_1, task_2])
4. Optimal tool selection from: extract_text, fetch_youtube_transcript, fetch_url, 
   summarize, analyze_sentiment, explain_code, answer_question, compare_content
5. Input references mapping to task IDs or 'initial'

DEPENDENCY RULES:
- extraction → comparison: comparison must wait for extractions to complete
- extraction → synthesis: synthesis must wait for all analysis tasks
- independent tasks can run in parallel (e.g., extracting from two files)
- avoid creating unnecessary dependencies

OUTPUT FORMAT (ONLY valid JSON, no markdown or explanation):
{
  "should_decompose": true|false,
  "tasks": [
    {
      "task_id": "task_1",
      "task_name": "Extract Text from Document A",
      "description": "Extract text from first uploaded PDF",
      "task_type": "extraction",
      "selected_tool": "extract_text",
      "dependencies": [],
      "input_references": {"file": "initial:document_a.pdf"},
      "expected_output": "Full text content of document A"
    },
    {
      "task_id": "task_2",
      "task_name": "Extract Text from Document B",
      "description": "Extract text from second uploaded PDF",
      "task_type": "extraction",
      "selected_tool": "extract_text",
      "dependencies": [],
      "input_references": {"file": "initial:document_b.pdf"},
      "expected_output": "Full text content of document B"
    },
    {
      "task_id": "task_3",
      "task_name": "Compare Documents",
      "description": "Compare findings and identify key differences",
      "task_type": "comparison",
      "selected_tool": "compare_content",
      "dependencies": ["task_1", "task_2"],
      "input_references": {"doc_a": "task_1", "doc_b": "task_2"},
      "expected_output": "Comparison results with key differences and similarities"
    },
    {
      "task_id": "task_4",
      "task_name": "Generate Final Report",
      "description": "Synthesize comparison results into a comprehensive report",
      "task_type": "synthesis",
      "selected_tool": "synthesize",
      "dependencies": ["task_3"],
      "input_references": {"comparison_data": "task_3"},
      "expected_output": "Final report summarizing analysis and findings"
    }
  ],
  "reasoning": "Request requires extracting from two sources and comparing results"
}

CRITICAL RULES:
1. Never create artificial tasks to seem complex - only decompose when genuinely needed
2. Maximum 6 tasks per plan - if request seems to require >6 tasks, reconsider scope
3. Avoid duplicate tool execution - if extract_text is already planned, don't add it again
4. Return false for single-step operations - don't decompose simple requests
5. Return valid JSON only - no explanation text, no markdown
"""


def should_decompose(request: PlanRequest) -> bool:
    """Quick heuristic check to decide if planning is needed."""
    query = request.user_query.strip().lower()
    
    # Simple queries - no decomposition needed
    simple_patterns = [
        # Single-step operations
        "summarize",
        "what is",
        "explain",
        "transcribe",
        "extract",
        "analyze",
        "sentiment",
    ]
    
    # Complex patterns requiring decomposition
    complex_patterns = [
        "compare",
        "difference",
        "contradiction",
        "relationship",
        "contrast",
        "both",
        "between",
        "across",
    ]
    
    # If complex pattern + multiple files/sources, likely needs decomposition
    has_complex = any(pattern in query for pattern in complex_patterns)
    has_multiple_sources = (
        request.has_files and 
        request.file_types and 
        (len(request.file_types) > 1 or query.count(" and ") > 0)
    )
    
    if has_complex and has_multiple_sources:
        return True
    
    # Multi-modal analysis
    if request.has_files and request.file_types:
        # Multiple files or mixed modalities (image + PDF, audio + text, etc.)
        modality_count = len(set(request.file_types))
        if modality_count > 1 and has_complex:
            return True
    
    return False


def parse_planning_response(response_text: str) -> Dict[str, Any]:
    """Parse LLM response, handling various JSON formats."""
    try:
        # Try direct JSON parse
        return json.loads(response_text)
    except json.JSONDecodeError:
        pass
    
    # Try to extract JSON from response
    import re
    match = re.search(r"\{[\s\S]*\}", response_text)
    if match:
        try:
            return json.loads(match.group(0))
        except json.JSONDecodeError:
            pass
    
    # Fallback
    return {"should_decompose": False, "reasoning": "Failed to parse planning response"}


def validate_plan(plan_data: Dict[str, Any]) -> tuple[bool, Optional[str]]:
    """Validate plan structure for correctness."""
    if not plan_data.get("tasks"):
        return True, None  # No tasks = simple request
    
    tasks = plan_data["tasks"]
    task_ids = set()
    
    # Check for duplicate IDs
    for task in tasks:
        task_id = task.get("task_id")
        if not task_id:
            return False, "Task missing task_id"
        if task_id in task_ids:
            return False, f"Duplicate task ID: {task_id}"
        task_ids.add(task_id)
    
    # Check for invalid dependencies
    for task in tasks:
        task_id = task.get("task_id")
        dependencies = task.get("dependencies", [])
        
        # Check self-dependency
        if task_id in dependencies:
            return False, f"Task {task_id} depends on itself"
        
        # Check unknown dependencies
        for dep_id in dependencies:
            if dep_id not in task_ids:
                return False, f"Task {task_id} depends on unknown task {dep_id}"
    
    # Check for circular dependencies (simple check)
    def has_circular(task_id: str, visited: set, rec_stack: set) -> bool:
        visited.add(task_id)
        rec_stack.add(task_id)
        
        task = next((t for t in tasks if t.get("task_id") == task_id), None)
        if not task:
            return False
        
        for dep_id in task.get("dependencies", []):
            if dep_id not in visited:
                if has_circular(dep_id, visited, rec_stack):
                    return True
            elif dep_id in rec_stack:
                return True
        
        rec_stack.remove(task_id)
        return False
    
    visited, rec_stack = set(), set()
    for task in tasks:
        if task.get("task_id") not in visited:
            if has_circular(task.get("task_id"), visited, rec_stack):
                return False, "Circular dependency detected in plan"
    
    # Check task count
    if len(tasks) > 6:
        return False, f"Plan has {len(tasks)} tasks (max 6)"
    
    return True, None


def create_task_plan(response_data: Dict[str, Any]) -> Optional[TaskPlan]:
    """Convert validated response data to TaskPlan object."""
    if not response_data.get("tasks"):
        return None
    
    plan_id = f"plan_{uuid.uuid4().hex[:8]}"
    tasks_data = response_data["tasks"]
    
    tasks = []
    for task_data in tasks_data:
        try:
            task = Task(
                task_id=task_data["task_id"],
                task_name=task_data["task_name"],
                description=task_data.get("description", ""),
                task_type=TaskType(task_data["task_type"]),
                selected_tool=task_data["selected_tool"],
                dependencies=task_data.get("dependencies", []),
                input_references=task_data.get("input_references", {}),
                expected_output=task_data.get("expected_output", ""),
            )
            tasks.append(task)
        except Exception as e:
            # Skip invalid tasks
            continue
    
    if not tasks:
        return None
    
    plan = TaskPlan(
        plan_id=plan_id,
        complexity_level="complex" if len(tasks) > 1 else "simple",
        total_tasks=len(tasks),
        tasks=tasks,
        created_at=time.time(),
    )
    
    return plan


async def plan_tasks_async(request: PlanRequest) -> PlanResponse:
    """
    Asynchronously plan task decomposition for a request.
    Returns whether decomposition is needed and optionally a TaskPlan.
    """
    start_time = time.time()
    
    # Quick heuristic check
    if not should_decompose(request):
        return PlanResponse(
            should_decompose=False,
            planning_duration_ms=round((time.time() - start_time) * 1000, 2),
            reasoning="Request matches single-step operation pattern"
        )
    
    # Use LLM to generate detailed plan
    user_msg = f"""
Request Analysis:
- Query: {request.user_query}
- Has files: {request.has_files}
- File types: {request.file_types or []}
- Detected intent: {request.detected_intent}

Should this request be decomposed into multiple tasks?
If yes, generate an execution plan with dependencies.
If no, explain why it's a simple operation.
"""
    
    try:
        response = invoke_llm(
            [
                SystemMessage(content=PLANNING_SYSTEM_PROMPT),
                HumanMessage(content=user_msg)
            ],
            max_tokens=settings.llm_task_max_tokens,
            stage="plan_tasks",
        )
        
        response_data = parse_planning_response(response.content)
        
    except Exception as e:
        if is_rate_limit_error(e):
            # Fallback to heuristic planning on rate limit
            return PlanResponse(
                should_decompose=False,
                planning_duration_ms=round((time.time() - start_time) * 1000, 2),
                reasoning="LLM rate-limited; using heuristic planning"
            )
        
        return PlanResponse(
            should_decompose=False,
            planning_duration_ms=round((time.time() - start_time) * 1000, 2),
            reasoning=f"Planning error (non-fatal): {str(e)}"
        )
    
    # Validate response
    if not response_data.get("should_decompose"):
        return PlanResponse(
            should_decompose=False,
            planning_duration_ms=round((time.time() - start_time) * 1000, 2),
            reasoning=response_data.get("reasoning", "LLM determined single-step operation")
        )
    
    # Validate plan structure
    is_valid, error_msg = validate_plan(response_data)
    if not is_valid:
        return PlanResponse(
            should_decompose=False,
            planning_duration_ms=round((time.time() - start_time) * 1000, 2),
            reasoning=f"Invalid plan generated: {error_msg}"
        )
    
    # Create TaskPlan object
    task_plan = create_task_plan(response_data)
    if not task_plan:
        return PlanResponse(
            should_decompose=False,
            planning_duration_ms=round((time.time() - start_time) * 1000, 2),
            reasoning="No valid tasks in plan"
        )
    
    planning_ms = round((time.time() - start_time) * 1000, 2)
    task_plan.planning_duration_ms = planning_ms
    
    return PlanResponse(
        should_decompose=True,
        plan=task_plan,
        planning_duration_ms=planning_ms,
        reasoning=response_data.get("reasoning", "Task decomposition required")
    )
