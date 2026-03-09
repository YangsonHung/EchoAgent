## 1. Project Setup

- [x] 1.1 Extend backend settings and `.env` examples with LLM, RPC sync, and streaming configuration.
- [x] 1.2 Add the LiteLLM dependency and keep existing FastAPI, Celery, Redis, and OpenAPI tooling aligned with the new change scope.

## 2. Email Authentication Alignment

- [x] 2.1 Keep the existing `fastapi-users` email auth routes and align registration, login, logout, and current-user behavior with the revised PRD.
- [x] 2.2 Align password validation, auth-facing schemas, and error messages for the email registration flow.
- [x] 2.3 Update backend auth tests to cover successful registration/login, duplicate email, invalid email, invalid password, and `GET /users/me`.

## 3. Data Model and Migration

- [x] 3.1 Add database models and migrations for `agent_profiles` and `platform_connections`.
- [x] 3.2 Add database models and migrations for `conversations`, `messages`, `reply_jobs`, and `llm_configs` with required indexes and uniqueness constraints.
- [x] 3.3 Add shared test factories or helpers for users, agent settings, conversations, messages, and reply jobs.

## 4. Agent Settings and Conversation APIs

- [x] 4.1 Implement the `agent_profiles` module with read/update APIs for persona, style, active platform, automatic reply state, and default model.
- [x] 4.2 Implement the `conversations` module with conversation list, conversation detail, message list, and manual message submission APIs.
- [x] 4.3 Wire the new schemas and routers into `api/v1` and ensure the OpenAPI document exposes the new endpoints.

## 5. Platform and Model Adapters

- [x] 5.1 Define the `PlatformAdapter` abstraction, shared types, and adapter registry.
- [x] 5.2 Implement a mock platform adapter that supports incremental sync, full sync, and reply sending for end-to-end development.
- [x] 5.3 Define the `LLMGateway` abstraction and implement the default LiteLLM adapter with streaming support and model configuration lookup.
- [x] 5.4 Implement the reply engine that builds prompt context from settings, conversation history, and triggering messages.

## 6. Automated Reply Runtime

- [x] 6.1 Replace the example Celery jobs with dedicated sync, reply generation, reply send, and retry tasks.
- [x] 6.2 Implement automated reply job creation, status transitions, prompt snapshots, and persisted reply messages.
- [x] 6.3 Implement delivery failure handling, retry bookkeeping, and structured logging for reply jobs.

## 7. Streaming and Realtime Workbench Updates

- [x] 7.1 Implement Redis-backed stream event publishing for reply start, chunk, completion, and failure events.
- [x] 7.2 Implement the SSE endpoint that forwards conversation stream events to authenticated clients.
- [x] 7.3 Ensure workbench clients can recover from disconnects by reloading stored messages and reconnecting to active streams.

## 8. Frontend Workbench

- [x] 8.1 Add login and registration routes, token persistence, and route guards for protected workbench pages.
- [x] 8.2 Build the main app shell with conversation sidebar, user info area, conversation panel, and mode toggle.
- [x] 8.3 Build the agent settings page with persona, style, platform, automatic reply, and model selection controls.
- [x] 8.4 Build the conversation detail view with message history, manual composer behavior, and automatic/manual mode handling.
- [x] 8.5 Add the SSE client layer and render streaming reply progress in the conversation UI.

## 9. Contract, Testing, and Operations

- [x] 9.1 Generate and adopt the OpenAPI client on the frontend for auth, settings, conversations, and messages.
- [x] 9.2 Update frontend mocks to support local development for auth, settings, conversations, messages, and streaming flows.
- [x] 9.3 Add backend tests for settings APIs, conversation APIs, adapters, and automated reply tasks.
- [x] 9.4 Add frontend component/page tests and at least one E2E flow for sign-in, settings, conversation viewing, and manual reply.
- [x] 9.5 Update Docker and operational documentation for API, worker, beat, Redis, Postgres, and LLM environment setup.
