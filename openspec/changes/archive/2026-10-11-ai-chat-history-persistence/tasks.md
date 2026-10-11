# Tasks

## 1. Database Models & Audit Association

- [x] 1.1 Create `app/models/chat.py` defining `ChatSession` and `ChatMessage` entity models with relationship cascade delete, register them in `app/models/__init__.py`, and verify registration via `tests/test_db_models.py`.
- [x] 1.2 Add nullable `session_id` column to `CommandAuditLog` in `app/models/audit_log.py` with foreign key mapping to `chat_sessions.id`, and verify model creation with pytest.

## 2. Service Layer & RESTful API Endpoints

- [x] 2.1 Create `app/schemas/chat.py` defining request and response schemas for session listing, detail retrieval, creation, and updating.
- [x] 2.2 Implement `app/services/conversation_service.py` providing session CRUD, initial query title extraction, smart context window assembly, and message turn persistence.
- [x] 2.3 Create `app/api/v1/chat_sessions.py` implementing endpoints under `/api/v1/agent/sessions` (`GET`, `POST`, `GET /{id}`, `PATCH /{id}`, `DELETE /{id}`) and register router in `app/api/v1/router.py`.
- [x] 2.4 Update `app/api/v1/agent.py` to accept optional `session_id`, integrate `ConversationService` for automatic session creation and message persistence upon stream completion.

## 3. Frontend Store & Cockpit Workspace Drawer

- [x] 3.1 Update `src/frontend/src/api/client.ts` adding methods for listing, retrieving, updating, and deleting chat sessions.
- [x] 3.2 Refactor `src/frontend/src/stores/chatStore.ts` to manage `sessions` array, `activeSessionId`, session switching, and persistent message synchronization while preserving gate actions.
- [x] 3.3 Implement collapsible Session History Drawer in `src/frontend/src/views/AgentCockpitView.vue` with temporal grouping (Today, Yesterday, Earlier), "+ New Chat", and inline rename/delete actions.
- [x] 3.4 Add localized strings for session history drawer, new chat, rename, and deletion in `src/frontend/src/i18n/index.ts`.

## 4. Testing & Verification

- [x] 4.1 Add automated test cases in `tests/test_agent_api.py` covering session CRUD, title generation, and message persistence, and verify all backend tests pass.
- [x] 4.2 Run `npm run build` in `src/frontend` to verify TypeScript compile and Vite production build succeed without errors.
