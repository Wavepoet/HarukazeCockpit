# Proposal

## Why

Currently, the AI SRE chat cockpit in `hzrukazeCockpit` operates in a purely in-memory, ephemeral state (`chatStore.ts`), where messages and security gate interception cards are permanently lost upon browser refresh or tab switching. Furthermore, the chat API (`POST /api/v1/agent/chat`) is stateless and depends on clients repeatedly transmitting raw in-memory history slices, lacking server-side persistence, session lifecycle management, and audit cross-referencing. Persisting conversations in PostgreSQL and providing structured session navigation elevates AI interactions into an auditable, traceable operational ledger for enterprise SRE environments.

## What Changes

- **Backend Persistence Models (`app/models/chat.py`)**:
  - Add `ChatSession` model storing session metadata (`id`, `title`, `agent_mode`, `target_device_id`, `summary`, `message_count`, `is_archived`, timestamps).
  - Add `ChatMessage` model storing message items (`id`, `session_id`, `sequence`, `role`, `content`, `reasoning_content`, `extra_metadata` with gate verdicts and code blocks, timestamps) with cascade deletion on session delete.
  - Enhance `CommandAuditLog` with an optional `session_id` reference to establish bi-directional traceability between security audit events and conversational prompts.
- **Service Layer Architecture (`app/services/conversation_service.py` & `agent_service.py`)**:
  - Introduce `ConversationService` encapsulating session CRUD, auto-titling from initial queries, smart context window assembly, and message persistence.
  - Refactor `agent.py` to leverage the service layer, keeping the controller lean and focused on SSE streaming protocol.
- **Session Management REST APIs (`/api/v1/agent/sessions`)**:
  - `GET /api/v1/agent/sessions`: List sessions with pagination and ordering by `updated_at`.
  - `POST /api/v1/agent/sessions`: Explicitly create a new session.
  - `GET /api/v1/agent/sessions/{session_id}`: Retrieve session details and message history.
  - `PATCH /api/v1/agent/sessions/{session_id}`: Rename title or archive session.
  - `DELETE /api/v1/agent/sessions/{session_id}`: Delete session and cascade delete its messages.
- **Chat Streaming Protocol Enhancement (`/api/v1/agent/chat`)**:
  - Accept optional `session_id`. If omitted, automatically create and return a new session in `event: meta`.
  - Server automatically loads recent context turns and persists user input and assistant stream output upon completion.
- **Frontend Session Drawer & Cockpit UX (`AgentCockpitView.vue`, `chatStore.ts`)**:
  - Add a collapsible Session Drawer on the left side of `AgentCockpitView.vue` with "+ New Chat", time-grouped history list (Today, Yesterday, Earlier), active session highlight, and inline delete/rename.
  - Update `chatStore.ts` to manage active sessions and sync messages with backend APIs while preserving existing gate resolution and streaming workflows.

## Capabilities

### Modified Capabilities

- `database-persistence-and-models`: Add declarative entity models `ChatSession` and `ChatMessage` to PostgreSQL persistence layer and link `CommandAuditLog` to `session_id`.
- `api-and-credential-service`: Add session CRUD endpoints under `/api/v1/agent/sessions` and integrate server-side session persistence into `/api/v1/agent/chat`.
- `web-cockpit-frontend`: Integrate a collapsible session history drawer, multi-session switching, and persistent conversation loading into the Agent Cockpit workspace.

## Impact

- **Database**: Two new tables `chat_sessions` and `chat_messages` registered under `Base.metadata`. One nullable column `session_id` added to `command_audit_logs`.
- **Backend APIs**: New router `/api/v1/agent/sessions` registered in `api_router`. `POST /api/v1/agent/chat` accepts optional `session_id` with backward-compatible fallback for requests without it.
- **Frontend**: `chatStore.ts` and `AgentCockpitView.vue` upgraded to support multi-session state and responsive drawer navigation. Existing Gate approval interactions remain fully preserved.
- **Tests**: Existing 105 pytest test cases continue passing; new test cases added for session CRUD, auto-titling, and persistent chat flow.
