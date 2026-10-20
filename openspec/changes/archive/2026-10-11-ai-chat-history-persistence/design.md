# Design

## Context

See `proposal.md` for background and motivation.
Currently, `HarukazeCockpit` provides a responsive AI SRE Cockpit (`AgentCockpitView.vue`), but stores messages strictly in an in-memory Pinia store (`chatStore.ts`). The backend endpoint `POST /api/v1/agent/chat` in `app/api/v1/agent.py` directly handles LLM streaming, inventory prompt assembly, command extraction, rule dry-run simulation, and audit logging within a single monolithic controller without database persistence or session abstractions.

## Goals / Non-Goals

**Goals:**
- Implement durable PostgreSQL persistence for AI conversations via `chat_sessions` and `chat_messages` tables.
- Establish clean architectural layering by introducing `ConversationService` to manage session lifecycle, auto-titling, context windowing, and message persistence.
- Provide full RESTful CRUD capabilities for sessions under `/api/v1/agent/sessions`.
- Enhance `POST /api/v1/agent/chat` with optional `session_id` support and graceful automatic session creation fallback.
- Integrate a responsive, collapsible Session History Drawer in `AgentCockpitView.vue` with "+ New Chat", time-grouped lists (Today, Yesterday, Earlier), inline renaming, and deletion.
- Link `CommandAuditLog.session_id` with `chat_sessions.id` to enable bi-directional audit drill-down.

**Non-Goals:**
- Modifying the underlying SSE transport protocol (`text/event-stream`) to WebSockets.
- Introducing external vector database / embedding stores (system prompt continues leveraging live `DeviceAsset` state).
- Multi-tenant operator role access segregation on individual sessions.

## Decisions

### 1. Data Model: Relational Container with JSONB Extension
- **Choice**: Separate `ChatSession` (metadata container) and `ChatMessage` (sequential turns), using a `JSONB` column `extra_metadata` on `ChatMessage`.
- **Rationale**: The existing frontend `ChatMessage` contains structured, variable sub-entities such as `gate` (verdict, rule, approval status), `codeBlock` (code, title, sha), and agent persona tags (`agentType`, `agentName`, `targetDevice`). Storing these in `extra_metadata` provides 1:1 structural fidelity with the frontend and avoids rigid column bloat.
- **Alternatives Considered**: Flattening gate fields into individual database columns. Rejected due to poor flexibility when rule verdicts or gate schemas evolve.

### 2. Service Layer Decoupling: `ConversationService`
- **Choice**: Create `app/services/conversation_service.py` to encapsulate all database queries, session creation, auto-titling, and message commit operations.
- **Rationale**: Prevents `agent.py` from growing into an unmaintainable 600+ line fat controller. Keeps route handlers concise and focused strictly on HTTP and SSE streaming mechanics.
- **Alternatives Considered**: Inlining session DB queries inside `agent.py`. Rejected due to violation of Single Responsibility Principle.

### 3. Graceful Auto-Titling and Auto-Session Provisioning
- **Choice**: When a chat request lacks `session_id`, `ConversationService` automatically creates a new `ChatSession`, derives an initial human-readable title (up to 16 characters extracted from the first query), and returns the new `session_id` in the initial `event: meta` SSE frame.
- **Rationale**: Eliminates friction for operators, preserves full backward compatibility with existing API callers and tests, and provides an immediate meaningful title in the UI drawer.

### 4. Smart Server-Side Context Assembly
- **Choice**: Context assembly occurs on the server:
  - Fixed System Prompt with active `DeviceAsset` inventory.
  - The first conversational prompt defining the initial task.
  - A sliding window of the most recent 8-10 turns.
- **Rationale**: Prevents client-side manipulation of history and ensures prompts remain strictly within LLM token budgets.

### 5. UI Architecture: Responsive Session Drawer
- **Choice**: Implement an inline collapsible sidebar drawer inside `AgentCockpitView.vue` that transitions smoothly between expanded (240px) and collapsed (toggle icon), organizing sessions into temporal groups (Today, Yesterday, Earlier).
- **Rationale**: Matches the visual design ethos of `HarukazeCockpit` (warm/notion dual themes, large border radius, crimson accents) while giving operators instant thread-switching capabilities.

## Risks / Trade-offs

- **[Risk: Client disconnect mid-stream drops response persistence]** → **Mitigation**: Wrap the generator consumer and database commit in a `try...finally` block; commit whatever tokens were generated before connection abort alongside any triggered gate events.
- **[Risk: Large volume of historical messages slows initial view load]** → **Mitigation**: Query sessions with `limit` / `offset` pagination, and query session detail with ordered message indexing (`idx_chat_messages_session_seq`).
- **[Risk: Session deletion leaves dangling message records]** → **Mitigation**: Configure SQLAlchemy relationship with `cascade="all, delete-orphan"` and foreign key constraint `ondelete="CASCADE"`.
