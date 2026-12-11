# Phase 3 Stage 4: Flight Recorder UI Guide

## Overview

The Flight Recorder dashboard provides three main views for exploring AI execution traces:

1. **Overview** - High-level metrics and recent activity
2. **Trace Explorer** - Browse trace history with pagination
3. **Trace Details** - Deep dive into a specific trace and its events

## Navigation

### Accessing Flight Recorder
1. Open INFERA AI frontend
2. Click **Flight Recorder** in the sidebar (new menu item with Activity icon)
3. Or navigate directly to `/flight-recorder`

### Tab Navigation
- **Overview** - View metrics dashboard
- **Trace History** - Browse all traces (always available)
- **Trace Details** - View details of selected trace (only when trace selected)

## Overview Dashboard

### Purpose
Provides a snapshot of system health and recent execution activity.

### Components

#### Metric Cards (Top Section)
Six cards displaying key metrics:

| Card | Metric | Description |
|------|--------|-------------|
| Trending Up | Total Traces | Cumulative count of all recorded traces |
| Check Circle | Successful | Traces with execution_status = "success" |
| Alert Circle | Failed | Traces with execution_status = "failure" |
| Clock | Avg Duration | Average execution time across all traces |
| Zap | Total Tokens | Sum of all tokens consumed (input+output) |
| Trending | Success Rate | Percentage of successful traces |

**Visual:** 
- Icon in top-right (semi-transparent)
- Metric value prominent (large font, colored text)
- Label below value (small, uppercase)
- Responsive grid: 1 col (mobile) → 2 col (tablet) → 3 col (desktop)

#### Recent Executions Table (Bottom Section)
Shows last 5 traces in a compact table.

**Columns:**
- **Status** - Badge (green=success, red=failure, yellow=in-progress)
- **Query** - Truncated query summary
- **Duration** - Human-readable (ms/s/min)
- **When** - Relative time ("2 min ago")
- **Tokens** - Token count or "—"

**Interaction:**
- Clicking a row navigates to Trace Details
- Hover effect highlights row

#### "Explore All Traces" Button
Large button at bottom linking to Trace History view.

**Visual:**
- Purple accent color
- Right arrow icon
- Subtle border and background

### Empty State
When no traces exist:
- Zap icon (centered)
- Message: "No traces recorded yet."
- Guidance: "Start a conversation to begin recording execution traces."

## Trace Explorer (History View)

### Purpose
Browse and paginate through all traces for the installation.

### Components

#### Trace List
Clickable list of traces, displaying:

```
┌─ [Status Badge] [Trace ID]            [Time]       [Duration]  [Tokens]
│  Query summary text...
└─ <click to view details>
```

**Fields:**
- **Status Badge:** Color-coded (success/failure/in-progress)
- **Trace ID:** Shortened to first 8 characters + "..."
- **Query Summary:** Truncated to fit
- **Time:** Relative time ("2 min ago", "3 hours ago")
- **Duration:** Human-readable (100ms, 1.5s, 2.1m)

**Interaction:**
- Hover: Row background changes to cardHover color
- Click: Opens Trace Details view

#### Pagination Controls (Bottom)
Three elements:
- **Previous Button:** Disabled on first page (offset=0)
- **Page Info:** "1 - 20" (showing current range)
- **Next Button:** Disabled on last page (returned < limit)

**Behavior:**
- Loads 20 traces per page
- Previous/Next update offset
- Page info updates immediately

### Empty State
When no traces match filter:
- Message: "No traces found"
- Centered in card with neutral styling

## Trace Details View

### Purpose
Inspect comprehensive metadata and execution timeline for a single trace.

### Components

#### Back Navigation
Text link: "← Back to History"
- Returns to Trace Explorer
- Clears selected trace

#### Metadata Cards (6-Column Grid)
Six cards displaying trace-level metrics:

| Card | Field | Value |
|------|-------|-------|
| Status | execution_status | "success", "failure", "in_progress" |
| Duration | total_duration_ms | Formatted (e.g., "2.5s") |
| Started | start_time | Relative time |
| Nodes | node_count | Integer or "—" |
| LLM Calls | llm_call_count | Integer or "—" |
| Total Tokens | total_tokens | Integer or "—" |

**Visual:**
- Light card background (infera-card)
- Border (infera-border)
- Label (small, uppercase, secondary color)
- Value (large, bold, primary color)
- Responsive grid: 1 col (mobile) → 2 col (tablet) → 3 col (desktop)

#### Execution Timeline Section
Large section below metadata displaying all events.

**Title:** "Execution Timeline"

**Content:** List of event cards (see ExecutionTimeline component below)

## Execution Timeline

### Purpose
Chronological visualization of all execution events for a trace.

### Event Card Structure
Each event card displays:

```
┌─○ Event Type    component_name
│  "2 min ago" • 150ms • success
│
│  [When expanded] ↓
│  Error: <error message>
│  Metadata:
│    key1: value1
│    key2: value2
└─
```

#### Event Card (Collapsed)
- **Timeline Dot:** Colored circle (left side)
  - Blue: NODE_* events
  - Purple: LLM_CALL_* events
  - Cyan: TOOL_CALL_* events
  - Amber: TASK_* events
  
- **Main Content (Left):**
  - Event type (humanized, e.g., "Node Completed")
  - Component name (smaller, secondary color)
  - Timeline: timestamp, duration, status
  
- **Status Badge (Right):**
  - Red "Error" badge (if error_message present)
  - Chevron icon (if expandable)

#### Event Card (Expanded)
Clicking the card reveals:

1. **Error Section (if present)**
   - Red background (semi-transparent)
   - Red border
   - Red text
   - Full error_message in monospace font

2. **Metadata Section**
   - "METADATA" label (uppercase, secondary color)
   - Monospace font
   - Key-value pairs:
     - Keys: purple (accent2)
     - Values: primary text color
   - Sanitized by backend (no credentials/secrets)

#### Interaction
- Click anywhere on card to expand/collapse
- Smooth transition
- Multiple cards can be expanded simultaneously

### Empty State
When no events exist:
- Message: "No events recorded"
- Centered in gray card with rounded corners

## Color Reference

### Status Colors
```
Success:      bg-emerald-500/10  text-emerald-400  border-emerald-500/30
Failure:      bg-red-500/10      text-red-400      border-red-500/30
In Progress:  bg-yellow-500/10   text-yellow-400   border-yellow-500/30
```

### Event Type Colors
```
NODE_*:       Blue (#3B82F6 / blue-400)
LLM_CALL_*:   Purple (#A855F7 / purple-400)
TOOL_CALL_*:  Cyan (#06B6D4 / cyan-400)
TASK_*:       Amber (#FBBF24 / amber-400)
```

### Generic Colors
```
Background:   #08090D (infera-bg)
Card:         #11131B (infera-card)
Text Primary: #F5F5F7 (infera-textPrimary)
Text Secondary: #9CA3AF (infera-textSecondary)
Border:       rgba(255,255,255,0.08) (infera-border)
Accent:       #8B5CF6 (infera-accent2 / purple)
```

## Typography

### Font Sizes
```
xs (11px):  "WORKSPACE" labels, metadata keys
sm (13px):  Card labels, table content
base (14px): Main text, navigation items
lg (15px):  Descriptions, prose
xl (24px):  Page title, section headers
```

### Font Weights
```
400: Regular text, body
500: Medium - table headers, labels
600: Semibold - headings, emphasis
```

## Responsive Behavior

### Mobile (<768px)
- Single column layouts
- Sidebar collapsible (icon-only mode)
- Full-width cards
- Pagination buttons horizontal (prev/next stacked)
- Event cards full width

### Tablet (768px - 1024px)
- 2-column grids
- Sidebar expanded
- Table-like layouts possible
- Pagination inline

### Desktop (>1024px)
- 3+ column grids
- Full sidebar navigation
- Dense table layouts
- Optimized spacing

## Loading & Error States

### Loading State
- Skeleton placeholders (animated gray boxes)
- Same height/width as final content
- Pulse animation
- Multiple skeletons if list expected

### Error State
- Red background (semi-transparent)
- Red border
- Red text
- Error message on first line
- "Retry" button on same line (small, secondary style)

### Empty State
- Centered icon (gray, semi-transparent)
- Helpful message
- Guidance text
- Neutral styling (not error)

## Keyboard & Accessibility

### Focus Management
- Tab key navigates interactive elements
- Enter/Space activates buttons
- Clear focus indicators (not documented but should exist)

### Screen Reader Considerations
- Semantic HTML (button, heading, table, link elements)
- ARIA labels on icon-only buttons (future enhancement)
- Status text descriptions for color-only indicators

## Performance Considerations

### Pagination
- 20 traces per page (default limit)
- Prevents overwhelming DOM with 1000+ list items
- Next button disabled when fewer than 20 results

### Events
- 1000 events max per request
- Expandable cards (one at a time for readability)
- Lazy expansion (metadata not parsed until expanded)

### Image/Network
- No images in Flight Recorder (icons only)
- Minimal API calls per view
- Efficient re-renders

## Component API Reference

### TraceOverview
**Props:**
- `installationId` (string) - Installation to load metrics for
- `onExploreTraces` () - Callback when "Explore All Traces" clicked

**Data Fetched:**
- `GET /api/traces?installation_id={id}&limit=100`

### TraceExplorer
**Props:**
- `installationId` (string)
- `conversationFilter` (string | undefined)
- `onConversationFilterChange` (function)
- `onTraceSelect` (function)

**Data Fetched:**
- `GET /api/traces?installation_id={id}&limit=20&offset={offset}&conversation_id={id}`

### TraceDetailView
**Props:**
- `trace` (TraceSummary)
- `installationId` (string)
- `onBack` () - Callback to return to history

**Data Fetched:**
- `GET /api/traces/{trace_id}?installation_id={id}`

### ExecutionTimeline
**Props:**
- `traceId` (string)
- `installationId` (string)

**Data Fetched:**
- `GET /api/traces/{trace_id}/events?installation_id={id}&limit=1000`

### EventCard
**Props:**
- `event` (ExecutionEvent)

**Interaction:**
- Click to expand/collapse
- Shows metadata on expand

## Common Tasks

### View All Traces
1. Click Flight Recorder nav item
2. Click "Explore All Traces" button on Overview
   OR
3. Click "Trace History" tab

### View Specific Trace Details
1. Navigate to Trace History
2. Click on trace in list
3. Automatically opens Trace Details view

### View Execution Events
1. Navigate to Trace Details
2. Scroll to "Execution Timeline" section
3. Expand individual events to see metadata

### Go Back to History
1. Click "Back to History" link in Trace Details
   OR
2. Click "Trace History" tab

### Paginate Through Traces
1. In Trace History view
2. Click "Next" button to load next 20 traces
3. Click "Previous" to go back
4. Current range shown between buttons

## Troubleshooting

### Traces Not Loading
1. Check if data exists (should see traces if chat has been used)
2. Click "Retry" button on error message
3. Refresh page and try again
4. Check backend is running (`/api/health` should return 200)

### Empty Timeline
1. Trace may still be processing (in_progress status)
2. Some simple queries may have few events
3. Refresh and try again

### No Metrics Displayed
1. Requires at least one completed trace
2. Start a conversation in Chat to generate traces
3. Return to Overview after trace completes

### Metadata Not Visible
1. Click on event card to expand
2. Only expanded events show metadata
3. Some events may have no metadata (expected)

## Future Enhancements

UI improvements under consideration:
- Advanced filtering (by status, date range, duration)
- Trace search by query summary
- Performance charts and insights
- Trace comparison view
- Export traces as JSON
- Real-time trace streaming
- Trace annotations/notes
- Bookmarked/starred traces
