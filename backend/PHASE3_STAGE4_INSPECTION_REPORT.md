# Phase 3 Stage 4: Flight Recorder Frontend - Inspection Report

**Date:** January 26, 2025  
**Status:** Pre-Implementation Architecture Analysis

## Executive Summary

The INFERA AI frontend is built with React 18, TypeScript, Vite, Tailwind CSS, and uses react-router-dom for navigation. The existing application has a clean, modular architecture with established patterns for API integration, state management, and component organization. Flight Recorder can integrate seamlessly using existing infrastructure without disrupting the chat experience.

## Frontend Architecture Analysis

### Technology Stack
- **Framework:** React 18.3.1 with TypeScript 5.6
- **Build Tool:** Vite 5.4.11
- **Routing:** react-router-dom 7.18.4
- **Styling:** Tailwind CSS 3.4 + PostCSS
- **Icons:** lucide-react 1.47.0
- **UI Components:** Custom react components (no external UI library)
- **State Management:** React hooks (useSSEChat, useState, useEffect)
- **Local Storage:** localStorage API for persistence

### Directory Structure
```
frontend/
├── src/
│   ├── api/
│   │   └── client.ts           # API client with SSE support
│   ├── components/             # Reusable components
│   │   ├── ChatWindow.tsx
│   │   ├── InputArea.tsx
│   │   ├── Sidebar.tsx         # Navigation & conversation list
│   │   └── ...
│   ├── hooks/
│   │   ├── useSSEChat.ts       # Chat SSE handling
│   │   └── ...
│   ├── layouts/
│   │   └── AppLayout.tsx       # Master layout with sidebar
│   ├── pages/                  # Route pages
│   │   ├── ChatPage.tsx
│   │   ├── DashboardPage.tsx
│   │   ├── PerformancePage.tsx
│   │   ├── ArchitecturePage.tsx
│   │   ├── SettingsPage.tsx
│   │   └── [FlightRecorderPage.tsx]  # NEW
│   ├── utils/
│   │   └── storage.ts          # localStorage management
│   ├── App.tsx                 # Route configuration
│   ├── main.tsx                # Entry point
│   └── index.css               # Global styles
├── tailwind.config.ts          # Design system
├── vite.config.ts
└── tsconfig.json
```

### Routing & Navigation

**Current Routes (AppLayout):**
- `/` → ChatPage (default)
- `/chat/:conversationId` → ChatPage with loaded conversation
- `/dashboard` → DashboardPage (capabilities overview)
- `/performance` → PerformancePage
- `/architecture` → ArchitecturePage
- `/settings` → SettingsPage

**New Route for Flight Recorder:**
- `/flight-recorder` → FlightRecorderPage (new)

**Navigation Links (Sidebar navItems):**
Located in `Sidebar.tsx` lines 35-40. Currently has 4 items:
- Chat, Dashboard, Performance, Architecture

**Will add:**
- Flight Recorder (new nav item)

### Design System & Theme

**Colors (Tailwind Config):**
```
infera: {
  bg: "#08090D",              // Main background
  bg2: "#0D0F15",             // Secondary bg
  card: "#11131B",            // Card background
  cardHover: "#171A24",       // Card hover state
  border: "rgba(255,255,255,0.08)",
  textPrimary: "#F5F5F7",     // Main text
  textSecondary: "#9CA3AF",   // Secondary text
  accent1: "#6366F1",         // Indigo (primary)
  accent2: "#8B5CF6",         // Purple (secondary)
  accent3: "#A78BFA",         // Purple light (tertiary)
}
```

**Typography:**
- Font: Inter (via Google Fonts)
- Sizes: 11px (xs), 13px (sm), 14px (base), 15px (lg), 24px (title)
- Weights: 300, 400, 500, 600, 700

**Components:**
- `.premium-card` - card wrapper
- `.custom-scrollbar` - styled scrollbar
- `.fade-in`, `.slide-up` - animations
- Smooth transitions (200-300ms)

### Installation ID Management

**Current Implementation:**
- Installation ID generated/stored once per session
- Used in `/api/chat` calls (api/client.ts, line 11-12)
- Passed as optional FormData parameter

**Location:**
- Generated on first chat message (useSSEChat hook)
- Stored locally for duration of session
- Not persisted across browser reloads (session-scoped)

**Will Reuse For Flight Recorder:**
- Same installation_id used in trace API calls
- Ensures data consistency between chat and traces
- No new installation ID generation

### API Client Pattern

**Current (api/client.ts):**
```typescript
export async function sendMessage(
  query: string,
  files: File[],
  sessionId: string,
  onEvent: (event: SSEEvent) => void,
  installationId?: string
): Promise<void> {
  const formData = new FormData();
  formData.append("query", query);
  formData.append("session_id", sessionId);
  if (installationId) {
    formData.append("installation_id", installationId);
  }
  // ... fetch with SSE handling
}
```

**Will Extend With:**
- `fetchTraces(installationId, conversationId?, limit?, offset?)` - GET /api/traces
- `fetchTraceDetails(traceId, installationId)` - GET /api/traces/{trace_id}
- `fetchTraceEvents(traceId, installationId, limit?, offset?, eventType?)` - GET /api/traces/{trace_id}/events

**Pattern:**
- Fetch API (not axios or fetch library)
- Error handling via try-catch
- JSON response parsing
- Query params for filtering
- No auth headers (installation_id is data scoping)

### Component Reuse Strategy

**Will Leverage:**
1. **Layout:** AppLayout.tsx + Sidebar.tsx (existing)
   - Add Flight Recorder nav item
   - Use existing header with status indicator

2. **Styling:** Existing Tailwind system
   - reuse color variables (infera-*)
   - reuse card, button, text classes
   - consistent animations and transitions

3. **Hooks:** useEffect, useState patterns
   - Similar to ChatPage loading/error handling
   - Pagination helpers

4. **Storage:** localStorage pattern
   - Use existing storage.ts utilities for installation ID
   - Extend if trace UI state needs persistence

### Installation ID Retrieval

**Current Flow (useSSEChat):**
1. Generate UUID if not in sessionStorage
2. Pass to sendMessage() on chat submit
3. Backend receives and associates with traces

**Will Retrieve For Flight Recorder:**
- Access via useSSEChat hook or separate hook
- Or retrieve from sessionStorage directly
- Same ID ensures chat <-> trace data linkage

### Error & Loading States

**Existing Patterns:**
- `isLoading` boolean state
- Conditional rendering of loading UI
- Error messages in SSEEvent type
- Empty state handling (see DashboardPage: "No recent conversations")

**Will Apply To:**
- Trace list loading skeleton
- Error boundaries for API failures
- Empty state for no traces
- Retry buttons on network errors

## Flight Recorder UI Architecture

### Main Components

1. **FlightRecorderPage.tsx** (new page)
   - Layout container
   - Tabs or section switcher
   - Delegates to sub-components

2. **TraceOverview.tsx** (new)
   - Display metrics: total traces, success rate, avg duration, tokens
   - Use existing card styling
   - Query `/api/traces` once on mount

3. **TraceExplorer.tsx** (new)
   - Trace history table/list
   - Filters: conversation_id, pagination
   - Click to view trace details
   - Reusable for multiple filters

4. **TraceDetailView.tsx** (new)
   - Modal or dedicated view
   - Show full trace metadata
   - Link to events

5. **ExecutionTimeline.tsx** (new)
   - Chronological event list
   - Visual distinction by event type
   - Expandable metadata
   - Lazy load events on scroll

6. **EventCard.tsx** (new)
   - Single event display
   - Component name, type, duration, status
   - Expandable metadata with sanitization

### File Structure (New)
```
frontend/src/
├── pages/
│   └── FlightRecorderPage.tsx   # Main page (router target)
├── components/
│   ├── FlightRecorder/          # Flight Recorder sub-components
│   │   ├── TraceOverview.tsx
│   │   ├── TraceExplorer.tsx
│   │   ├── TraceDetailView.tsx
│   │   ├── ExecutionTimeline.tsx
│   │   ├── EventCard.tsx
│   │   └── FilterPanel.tsx      # Reusable filters
│   └── ...
├── api/
│   └── traces.ts                # New API client for traces
└── utils/
    └── traces.ts                # Format/parse trace data
```

## API Integration Plan

### New API Module (api/traces.ts)

```typescript
export interface Trace {
  trace_id: string;
  conversation_id: string | null;
  query_summary: string | null;
  execution_status: "success" | "failure" | "in_progress";
  start_time: string;      // ISO 8601
  end_time: string | null;
  total_duration_ms: number | null;
  model_used: string | null;
  total_tokens: number | null;
  event_summary: {
    total_events: number;
    by_type: Record<string, number>;
  };
}

export interface ExecutionEvent {
  event_id: string;
  event_type: string;
  component_name: string;
  timestamp: string;        // ISO 8601
  duration_ms: number | null;
  status: string | null;
  metadata: Record<string, any>;
  error_message: string | null;
}

export async function fetchTraces(
  installationId: string,
  options?: {
    conversationId?: string;
    limit?: number;
    offset?: number;
  }
): Promise<{ data: Trace[]; total: number; returned: number }>

export async function fetchTraceDetails(
  traceId: string,
  installationId: string
): Promise<Trace>

export async function fetchTraceEvents(
  traceId: string,
  installationId: string,
  options?: {
    limit?: number;
    offset?: number;
    eventType?: string;
  }
): Promise<{ data: ExecutionEvent[]; total: number; returned: number }>
```

### Pagination Handling
- Use offset/limit pattern matching backend
- Store pagination state in React component state
- Provide prev/next buttons or infinite scroll

### Error Handling
- 404 → trace not found or ownership mismatch
- 422 → validation error (show user message)
- 500 → server error (show retry button)
- Network error → offline indicator + retry

## Data Display Strategy

### Overview Dashboard
Metrics derived from `/api/traces` response:
- Total traces: sum of all results
- Successful: count where execution_status == "success"
- Failed: count where execution_status == "failure"
- Avg duration: mean(total_duration_ms)
- Token usage: sum(total_tokens)
- Recent activity: show last 5 traces

### Trace Explorer Table Columns
- Trace ID (shortened, copy button)
- Status (badge: green/red/yellow)
- Start Time (formatted: "2 min ago")
- Duration (ms or s)
- Tokens (if available)
- Event Count (from event_summary.total_events)
- Actions (view details)

### Timeline Display
- Vertical timeline with circles for events
- Color-coded by event type:
  - Blue: NODE_* events
  - Purple: LLM_CALL_*
  - Teal: TOOL_CALL_*
  - Yellow: TASK_* events
- Each event expandable to show metadata

## Constraints & Integration Notes

### No Breaking Changes
- Existing ChatPage, chat functionality untouched
- Sidebar nav items remain functional
- AppLayout structure unchanged
- LocalStorage chat data unmodified

### Installation ID Consistency
- Flight Recorder uses SAME installation_id as chat
- No duplicate IDs generation
- Ensures trace data maps to conversation context

### Real Data Only
- No mock traces in production
- All data fetched from `/api/traces*` endpoints
- Handle empty states gracefully

### No Sensitive Data Exposure
- Metadata already sanitized by backend
- Never display raw prompts, credentials, secrets
- Respect backend's field filtering

### Responsive Design
- Desktop-first (1920px+ optimized)
- Tablet support (768px+)
- Mobile minimal (single column, collapsed sidebar)

## Testing Strategy

### Unit Tests (Not In Scope - Frontend Not Tested In Phases 1-3)
- Component rendering
- Pagination logic
- Filter state management

### Integration Tests (Priority)
1. Navigation: Flight Recorder sidebar link works
2. Overview: Loads metrics from real API
3. Explorer: Trace list loads and pagionates
4. Details: Clicking trace shows detail view
5. Timeline: Events display chronologically
6. Filters: Conversation filter works
7. Errors: 404/422/500 handled gracefully
8. Empty: No traces shows helpful message
9. Refresh: Data updates after refresh
10. Stale Prevention: Switching traces clears events

### Manual Testing
- Verify real trace data appears
- Test pagination with 50+ traces
- Filter by conversation (if data available)
- Expand event metadata
- Check responsive layouts
- Verify no console errors
- Check production build

## Files to Modify

### App.tsx
- Add new route: `<Route path="/flight-recorder" element={<FlightRecorderPage />} />`

### Sidebar.tsx
- Add Flight Recorder nav item with lucide icon (Activity or LogSquare)
- Insert after Performance, before Architecture

### tailwind.config.ts
- May add new color variables if timeline needs more distinctions (optional)

## Files to Create

1. `frontend/src/pages/FlightRecorderPage.tsx`
2. `frontend/src/api/traces.ts`
3. `frontend/src/components/FlightRecorder/TraceOverview.tsx`
4. `frontend/src/components/FlightRecorder/TraceExplorer.tsx`
5. `frontend/src/components/FlightRecorder/TraceDetailView.tsx`
6. `frontend/src/components/FlightRecorder/ExecutionTimeline.tsx`
7. `frontend/src/components/FlightRecorder/EventCard.tsx`
8. `frontend/src/components/FlightRecorder/FilterPanel.tsx` (optional)
9. `frontend/src/utils/traces.ts` (optional helper functions)

## Implementation Checklist

- [ ] Step 1: Create API client (api/traces.ts)
- [ ] Step 2: Update routing (App.tsx)
- [ ] Step 3: Add sidebar nav item (Sidebar.tsx)
- [ ] Step 4: Create FlightRecorderPage container
- [ ] Step 5: Implement TraceOverview component
- [ ] Step 6: Implement TraceExplorer component
- [ ] Step 7: Implement TraceDetailView component
- [ ] Step 8: Implement ExecutionTimeline component
- [ ] Step 9: Implement EventCard component
- [ ] Step 10: Integration testing
- [ ] Step 11: Documentation

## Conclusion

The INFERA AI frontend has a clean, modular architecture that easily accommodates the Flight Recorder dashboard. No breaking changes required. The existing design system, routing, component patterns, and storage utilities can be extended to support trace retrieval and visualization. Implementation should follow established conventions for consistency and maintainability.

**Next Step:** Begin implementation starting with API client, then UI components layer by layer.
