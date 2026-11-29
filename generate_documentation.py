#!/usr/bin/env python3
"""
Generate comprehensive INFERA AI project documentation as PDF.
"""

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image
from reportlab.lib import colors
from datetime import datetime

# Create PDF document
pdf_path = "INFERA_AI_Project_Documentation.pdf"
doc = SimpleDocTemplate(pdf_path, pagesize=letter,
                       rightMargin=0.75*inch, leftMargin=0.75*inch,
                       topMargin=0.75*inch, bottomMargin=0.75*inch)

# Container for PDF elements
elements = []

# Define custom styles
styles = getSampleStyleSheet()
title_style = ParagraphStyle(
    'CustomTitle',
    parent=styles['Heading1'],
    fontSize=28,
    textColor=colors.HexColor('#1e3a8a'),
    spaceAfter=12,
    alignment=TA_CENTER,
    fontName='Helvetica-Bold'
)

heading1_style = ParagraphStyle(
    'CustomHeading1',
    parent=styles['Heading1'],
    fontSize=18,
    textColor=colors.HexColor('#2563eb'),
    spaceAfter=12,
    spaceBefore=12,
    fontName='Helvetica-Bold'
)

heading2_style = ParagraphStyle(
    'CustomHeading2',
    parent=styles['Heading2'],
    fontSize=14,
    textColor=colors.HexColor('#3b82f6'),
    spaceAfter=10,
    spaceBefore=10,
    fontName='Helvetica-Bold'
)

normal_style = ParagraphStyle(
    'CustomNormal',
    parent=styles['Normal'],
    fontSize=10,
    alignment=TA_JUSTIFY,
    spaceAfter=8
)

# ===== TITLE PAGE =====
elements.append(Spacer(1, 2*inch))
elements.append(Paragraph("INFERA AI", title_style))
elements.append(Spacer(1, 0.3*inch))
elements.append(Paragraph("Multimodal AI Agent Platform", heading1_style))
elements.append(Spacer(1, 0.2*inch))
elements.append(Paragraph("Project Documentation", styles['Normal']))
elements.append(Spacer(1, 0.3*inch))
elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", styles['Normal']))
elements.append(PageBreak())

# ===== TABLE OF CONTENTS =====
elements.append(Paragraph("Table of Contents", heading1_style))
elements.append(Spacer(1, 0.2*inch))
toc_items = [
    "1. Project Overview",
    "2. Architecture & Tech Stack",
    "3. Core Modules & Components",
    "4. Frontend Architecture",
    "5. Backend Architecture",
    "6. Execution Phases (Phase 1-3)",
    "7. Chat Persistence & State Management",
    "8. API Endpoints & Data Models",
    "9. Execution Flow & Performance",
    "10. Future Enhancements & Roadmap"
]
for item in toc_items:
    elements.append(Paragraph(item, normal_style))
elements.append(PageBreak())

# ===== SECTION 1: PROJECT OVERVIEW =====
elements.append(Paragraph("1. Project Overview", heading1_style))
elements.append(Spacer(1, 0.1*inch))

overview_text = """
INFERA AI is a production-ready multimodal AI agent platform designed to process complex user queries 
through a sophisticated three-phase execution pipeline. The system integrates large language models (LLMs), 
retrieval-augmented generation (RAG), task decomposition, parallel execution, and result fusion to deliver 
intelligent, context-aware responses.
"""
elements.append(Paragraph(overview_text, normal_style))

elements.append(Paragraph("Key Objectives:", heading2_style))
objectives = [
    "Process multimodal user inputs (text, documents, videos, web content)",
    "Decompose complex queries into executable tasks with dependency tracking",
    "Execute tasks in parallel while respecting dependencies",
    "Persist conversation history with no duplicate entries",
    "Provide real-time feedback and streaming responses",
    "Maintain conversation context across sessions"
]
for obj in objectives:
    elements.append(Paragraph(f"• {obj}", normal_style))

elements.append(Spacer(1, 0.2*inch))
elements.append(Paragraph("Technology Stack:", heading2_style))

tech_data = [
    ["Component", "Technology"],
    ["Frontend", "React + TypeScript, TailwindCSS, Lucide Icons"],
    ["Backend", "FastAPI (Python), LangGraph, LangChain"],
    ["LLM", "Claude 3.5 Sonnet (Anthropic)"],
    ["RAG", "LangChain RAG Pipeline, Chroma Vector DB"],
    ["Task Execution", "LangGraph State Machine, Async/Await"],
    ["Deployment", "Docker, Docker Compose"],
    ["Database", "SQLite (telemetry, chat history)"],
]
tech_table = Table(tech_data, colWidths=[2*inch, 3.5*inch])
tech_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 11),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
]))
elements.append(tech_table)
elements.append(PageBreak())

# ===== SECTION 2: ARCHITECTURE & TECH STACK =====
elements.append(Paragraph("2. Architecture & Tech Stack", heading1_style))
elements.append(Spacer(1, 0.1*inch))

arch_text = """
INFERA AI follows a three-tier architecture: a React frontend for user interaction, a FastAPI backend 
for business logic and orchestration, and an integrated LLM/RAG layer for intelligent processing.
"""
elements.append(Paragraph(arch_text, normal_style))

elements.append(Paragraph("2.1 Frontend Architecture", heading2_style))
frontend_text = """
The frontend is built with React and TypeScript, providing a responsive chat interface with 
support for file uploads, real-time streaming, and task visualization. Key components include:
"""
elements.append(Paragraph(frontend_text, normal_style))

frontend_components = [
    "ChatPage: Main interface for user interactions",
    "ChatWindow: Message display and history",
    "InputArea: User input with file attachment",
    "TaskPlanTrace: Visualizes task execution graph",
    "Sidebar: Conversation management and navigation",
    "ExtractedPanel: Shows extracted data from documents"
]
for comp in frontend_components:
    elements.append(Paragraph(f"• {comp}", normal_style))

elements.append(Paragraph("2.2 Backend Architecture", heading2_style))
backend_text = """
The backend uses FastAPI for REST API endpoints and LangGraph for agentic orchestration. 
It implements a three-phase execution pipeline with async/await for non-blocking operations.
"""
elements.append(Paragraph(backend_text, normal_style))

backend_modules = [
    "app/main.py: FastAPI application entry point",
    "app/api/routes.py: REST endpoints with SSE streaming",
    "app/agent/graph.py: LangGraph state machine definition",
    "app/agent/nodes.py: Execution nodes (plan, validate, execute, aggregate)",
    "app/agent/state.py: Conversation and execution state",
    "app/rag/pipeline.py: RAG pipeline for document processing",
    "app/tools/: Tool registry and execution (YouTube, web fetcher, extractor)",
    "app/llm_client.py: Claude LLM client initialization"
]
for module in backend_modules:
    elements.append(Paragraph(f"• {module}", normal_style))

elements.append(PageBreak())

# ===== SECTION 3: CORE MODULES & COMPONENTS =====
elements.append(Paragraph("3. Core Modules & Components", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("3.1 LangGraph State Machine", heading2_style))
state_text = """
The core execution engine uses LangGraph to define a state machine with four main nodes:
Plan Tasks, Validate Plan, Execute Task Graph, and Aggregate Results. Each node is 
defined as an async function that processes the conversation state.
"""
elements.append(Paragraph(state_text, normal_style))

elements.append(Paragraph("3.2 RAG Pipeline", heading2_style))
rag_text = """
The RAG pipeline processes uploaded documents through chunking, embedding, and vector storage. 
Retrieved context is injected into LLM prompts to ground responses in document content.
"""
elements.append(Paragraph(rag_text, normal_style))

elements.append(Paragraph("3.3 Tool Registry", heading2_style))
tools_text = """
The tool registry manages execution of specialized tools: YouTube video processing, 
web content fetching, data extraction, and task scheduling. Tools are dynamically 
registered and can be called by the LLM during task execution.
"""
elements.append(Paragraph(tools_text, normal_style))

elements.append(Paragraph("3.4 Telemetry & Performance Monitoring", heading2_style))
telemetry_text = """
Telemetry captures execution metrics: token usage, LLM API costs, execution duration, 
and task performance. Data is stored in SQLite and exposed via performance analytics endpoints.
"""
elements.append(Paragraph(telemetry_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 4: FRONTEND ARCHITECTURE =====
elements.append(Paragraph("4. Frontend Architecture", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("4.1 State Management & Hooks", heading2_style))
state_mgmt_text = """
The useSSEChat hook manages conversation state, handles Server-Sent Events (SSE) for 
streaming responses, and coordinates with local storage for persistence. Key state includes:
"""
elements.append(Paragraph(state_mgmt_text, normal_style))

state_items = [
    "currentConversationId: Active conversation ID",
    "messages: Array of message objects with timestamps",
    "isLoading: Stream completion status",
    "taskPlan: Current task execution plan",
    "cost: Accumulated LLM API costs"
]
for item in state_items:
    elements.append(Paragraph(f"• {item}", normal_style))

elements.append(Paragraph("4.2 Chat Persistence System", heading2_style))
persistence_text = """
Chat persistence is implemented through three layers: in-memory state (useSSEChat), 
local storage (storage.ts), and backend session persistence. Deduplication logic 
ensures no duplicate conversation entries in the sidebar.
"""
elements.append(Paragraph(persistence_text, normal_style))

elements.append(Paragraph("4.3 Real-Time Updates", heading2_style))
realtime_text = """
SSE (Server-Sent Events) enables real-time streaming of responses from the backend. 
The frontend listens to event streams and updates UI components as data arrives, 
providing users with live feedback during processing.
"""
elements.append(Paragraph(realtime_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 5: BACKEND ARCHITECTURE =====
elements.append(Paragraph("5. Backend Architecture", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("5.1 FastAPI Routes", heading2_style))
routes_text = """
The FastAPI application exposes REST endpoints for chat completion, file uploads, 
conversation management, and performance analytics. All streaming responses use SSE 
for real-time delivery.
"""
elements.append(Paragraph(routes_text, normal_style))

api_endpoints = [
    "POST /chat: Stream chat completions with task decomposition",
    "POST /upload: Upload and process documents for RAG",
    "GET /conversations: Retrieve conversation history",
    "GET /conversations/{id}: Fetch specific conversation",
    "DELETE /conversations/{id}: Delete conversation",
    "GET /performance: Retrieve performance metrics"
]
for endpoint in api_endpoints:
    elements.append(Paragraph(f"• {endpoint}", normal_style))

elements.append(Paragraph("5.2 Async Event Loop Architecture", heading2_style))
async_text = """
Phase 2 execution uses native async/await throughout. The route handler uses astream() 
for streaming LangGraph output, and all task nodes are defined as async functions that 
await operations rather than using asyncio.run() (which causes nested event loop errors).
"""
elements.append(Paragraph(async_text, normal_style))

elements.append(Paragraph("5.3 LLM Integration", heading2_style))
llm_text = """
The LLM client wraps Anthropic's Claude 3.5 Sonnet model with error handling, 
token counting, and cost tracking. Function calling enables the LLM to invoke 
tools and trigger specific agent behaviors.
"""
elements.append(Paragraph(llm_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 6: EXECUTION PHASES =====
elements.append(Paragraph("6. Execution Phases (Phase 1-3)", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("6.1 Phase 1: Intent Recognition & RAG", heading2_style))
phase1_text = """
Phase 1 analyzes user input and retrieves relevant context. The system determines 
if the query requires document retrieval, web search, or external tool invocation. 
RAG embeddings are queried to fetch related content, which is then included in 
the LLM prompt for grounded reasoning.
"""
elements.append(Paragraph(phase1_text, normal_style))

elements.append(Paragraph("6.2 Phase 2: Task Decomposition & Planning", heading2_style))
phase2_text = """
Phase 2 breaks down complex queries into executable tasks with dependency tracking. 
The LLM generates a task execution graph specifying which tasks can run in parallel 
and which must wait for dependencies. This enables efficient concurrent execution 
of independent operations.
"""
elements.append(Paragraph(phase2_text, normal_style))

phase2_nodes = [
    "Plan Tasks Node: LLM generates task graph",
    "Validate Plan Node: Checks feasibility and consistency",
    "Execute Task Graph Node: Runs tasks with async/await",
    "Aggregate Results Node: Merges results for final response"
]
for node in phase2_nodes:
    elements.append(Paragraph(f"• {node}", normal_style))

elements.append(Paragraph("6.3 Phase 3: Result Fusion & Response Generation", heading2_style))
phase3_text = """
Phase 3 aggregates results from all executed tasks and generates a coherent 
final response. The LLM synthesizes information, resolves conflicts, and 
formats output according to user preferences.
"""
elements.append(Paragraph(phase3_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 7: CHAT PERSISTENCE =====
elements.append(Paragraph("7. Chat Persistence & State Management", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("7.1 Conversation Data Model", heading2_style))
conversation_model = [
    ["Field", "Type", "Description"],
    ["id", "UUID", "Unique conversation identifier"],
    ["title", "String", "Auto-generated conversation title"],
    ["createdAt", "Timestamp", "Creation timestamp"],
    ["updatedAt", "Timestamp", "Last update timestamp"],
    ["messages", "Array", "Array of message objects"],
    ["messageCount", "Integer", "Total messages in conversation"],
    ["version", "Integer", "Schema version for migrations"],
]
conv_table = Table(conversation_model, colWidths=[1.2*inch, 1*inch, 2.3*inch])
conv_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 10),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
]))
elements.append(conv_table)
elements.append(Spacer(1, 0.2*inch))

elements.append(Paragraph("7.2 Deduplication Strategy", heading2_style))
dedup_text = """
To prevent duplicate entries in the sidebar, the system implements deduplication at two layers:
1. In storage.getConversations(): Removes duplicate IDs, keeps most recent
2. In saveConversation(): Checks for existing IDs before writing
Sidebar polling (2s intervals) refreshes the conversation list without redundancy.
"""
elements.append(Paragraph(dedup_text, normal_style))

elements.append(Paragraph("7.3 Conversation ID Creation Timing", heading2_style))
timing_text = """
A critical fix ensures conversation IDs are created immediately in submit() before any 
async operations. This prevents the stale closure problem where multiple messages in 
quick succession would create multiple conversations.
"""
elements.append(Paragraph(timing_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 8: API ENDPOINTS & DATA MODELS =====
elements.append(Paragraph("8. API Endpoints & Data Models", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("8.1 Message Data Model", heading2_style))
message_model = [
    ["Field", "Type", "Description"],
    ["id", "UUID", "Message identifier"],
    ["role", "Enum", "user, assistant, or system"],
    ["content", "String", "Message text"],
    ["timestamp", "Number", "Unix timestamp for ordering"],
    ["taskPlan", "Object", "Task execution graph (if applicable)"],
    ["extractedData", "Object", "Data extracted from documents"],
]
msg_table = Table(message_model, colWidths=[1.2*inch, 1*inch, 2.3*inch])
msg_table.setStyle(TableStyle([
    ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2563eb')),
    ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
    ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
    ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
    ('FONTSIZE', (0, 0), (-1, 0), 10),
    ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
    ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
    ('GRID', (0, 0), (-1, -1), 1, colors.grey),
]))
elements.append(msg_table)
elements.append(Spacer(1, 0.2*inch))

elements.append(Paragraph("8.2 Task Plan Schema", heading2_style))
taskplan_text = """
Task plans represent the execution graph generated during Phase 2. Each task includes:
- id: Unique task identifier
- name: Human-readable task name
- description: Task description
- dependencies: List of task IDs this task depends on
- status: pending, executing, completed, or failed
- result: Output after execution
- duration: Execution time in milliseconds
"""
elements.append(Paragraph(taskplan_text, normal_style))

elements.append(Paragraph("8.3 Key Endpoints Detail", heading2_style))
elements.append(Paragraph("POST /chat", heading2_style))
chat_detail = """
Streams chat completion with task decomposition. Accepts:
- conversationId (optional): Resume existing conversation
- messages: Array of message objects
- files: Uploaded documents for RAG context

Returns SSE stream with:
- assistant messages
- task plan updates
- cost tracking
"""
elements.append(Paragraph(chat_detail, normal_style))

elements.append(PageBreak())

# ===== SECTION 9: EXECUTION FLOW =====
elements.append(Paragraph("9. Execution Flow & Performance", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("9.1 Request Flow Diagram", heading2_style))
flow_text = """
1. User sends message via ChatPage
2. useSSEChat hook creates/retrieves conversationId
3. POST /chat sent to backend
4. Phase 1: LLM analyzes intent, RAG retrieves context
5. Phase 2: LLM decomposes into tasks, generates execution graph
6. Phase 2 Validation: Plan checked for feasibility
7. Phase 2 Execution: Tasks executed in parallel (respecting dependencies)
8. Phase 3: Results aggregated, final response generated
9. SSE stream delivers updates to frontend in real-time
10. Frontend updates UI, stores conversation in local storage
"""
elements.append(Paragraph(flow_text, normal_style))

elements.append(Paragraph("9.2 Async Event Loop Architecture", heading2_style))
loop_text = """
The backend maintains a single event loop across the entire request. All task nodes 
are async functions that await I/O operations:
- plan_tasks_node: async def, awaits LLM calls
- validate_plan_node: async def, awaits validation checks
- execute_task_graph_node: async def, awaits task execution with asyncio.gather()
- aggregate_task_results_node: async def, awaits result compilation

The route uses astream() (not stream()) to properly consume async generator output.
"""
elements.append(Paragraph(loop_text, normal_style))

elements.append(Paragraph("9.3 Performance Metrics", heading2_style))
metrics_text = """
Key performance indicators tracked via telemetry:
- LLM API latency: Time for Claude calls
- Task execution duration: Per-task and total time
- Token usage: Input/output tokens, cost tracking
- Streamed chunk latency: Real-time update frequency
- Storage operations: Conversation save/load times
- RAG retrieval latency: Document embedding and search
"""
elements.append(Paragraph(metrics_text, normal_style))

elements.append(PageBreak())

# ===== SECTION 10: FUTURE ENHANCEMENTS =====
elements.append(Paragraph("10. Future Enhancements & Roadmap", heading1_style))
elements.append(Spacer(1, 0.1*inch))

elements.append(Paragraph("10.1 Planned Improvements", heading2_style))
improvements = [
    "Multi-model support: Add GPT-4, Claude Haiku for cost optimization",
    "Advanced RAG: Hybrid search (BM25 + semantic), re-ranking",
    "Persistent task history: Store and replay task execution graphs",
    "User authentication: Role-based access control",
    "Advanced analytics: Per-user metrics, usage trends",
    "Mobile app: Native iOS/Android applications",
    "Offline mode: Cache RAG context for offline queries",
    "Custom tools: User-defined tool creation interface"
]
for imp in improvements:
    elements.append(Paragraph(f"• {imp}", normal_style))

elements.append(Paragraph("10.2 Scalability & Production Readiness", heading2_style))
scalability_text = """
Current implementation is production-ready with:
- Containerized deployment (Docker)
- Horizontal scaling via multiple API instances
- Async/await for high concurrency
- Local storage for conversation persistence
- Performance monitoring and telemetry
- Error handling and graceful degradation
- Input validation and security checks

Future: Redis for distributed caching, PostgreSQL for scalable storage, 
Kubernetes orchestration for auto-scaling.
"""
elements.append(Paragraph(scalability_text, normal_style))

elements.append(Paragraph("10.3 Testing & Quality Assurance", heading2_style))
qa_text = """
Quality assurance includes:
- Unit tests: 41+ tests for core logic
- Integration tests: Chat pipeline, RAG, task execution
- End-to-end tests: Full user workflows
- Performance tests: Latency and throughput benchmarks
- Security tests: Input validation, injection prevention
- Load tests: Concurrent user handling
"""
elements.append(Paragraph(qa_text, normal_style))

elements.append(Spacer(1, 0.3*inch))
elements.append(Paragraph("___", normal_style))
elements.append(Spacer(1, 0.2*inch))
elements.append(Paragraph("End of Documentation", heading2_style))
elements.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))

# Build PDF
doc.build(elements)
print(f"✓ Documentation generated successfully: {pdf_path}")
