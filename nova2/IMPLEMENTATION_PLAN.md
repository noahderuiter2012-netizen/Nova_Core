# NOVA 2.0 — Implementation Plan

## Phase 1 — Foundation (active)

### Implemented in the foundation branch
- [x] Isolated `nova2/` foundation on `nova-2.0-foundation`.
- [x] Local-first AI configuration with Ollama as the no-API-key default.
- [x] Enforce local-only inference by default; external model providers are blocked unless explicitly enabled.
- [x] OpenAI-compatible adapter supports local Ollama and optional hosted providers.
- [x] FastAPI service with liveness/readiness endpoints.
- [x] Async SQLAlchemy database session layer and initial account/conversation/message models.
- [x] Initial PostgreSQL schema migration.
- [x] Clerk-compatible JWT verification boundary using issuer/JWKS validation.
- [x] Provider-independent chat interface with an OpenAI-compatible adapter.
- [x] Authenticated chat endpoint with per-account conversation ownership checks.
- [x] Account-scoped conversation listing and history retrieval endpoints.
- [x] Automatic titles for new conversations and latest-message context selection.
- [x] Capability-status endpoint that reports configured AI provider without exposing credentials.
- [x] Initial responsive React + TypeScript web client with cyan orb, Clerk sign-in, chat, and conversation history.
- [x] Environment template, Dockerfile, and GitHub Actions workflow.
- [x] Original Nova personality and privacy-aware voice specification.

### Still required before Phase 1 can be called complete
- [ ] Provision a free/locally managed PostgreSQL database and apply SQL migrations.
- [ ] Configure sign-in for the web app.
- [ ] Install Ollama and a suitable local model on a compatible computer.
- [ ] Add integration tests using a disposable test database and mocked model provider.
- [ ] Verify frontend production build and authenticated frontend-to-backend flow.
- [ ] Establish a zero-cost hosting approach without enabling paid services.
- [ ] Verify authenticated requests and persistence end-to-end.

### Acceptance criteria
- API starts from documented instructions.
- Health endpoints return expected status.
- CI lint and tests pass.
- No secrets are committed.
- Unauthenticated requests cannot access chat data.
- A user can only access conversations belonging to their authenticated account.
- Local AI requests work without a paid API key.

## Phase 2 — Cross-device identity and persistence
- [x] Initial sign-in integration in the web client.
- [x] Conversation listing and retrieval endpoints.
- [ ] Finish hosted sign-in and account lifecycle configuration.
- [ ] Add device/session management and revocation.
- [ ] Add conversation rename and deletion endpoints.
- Add data export and account deletion workflows.

**Exit:** The user can sign in from multiple devices and access the same securely scoped conversation history.

## Phase 3 — Intelligence and personality
- [x] Configurable local-first model connection.
- [ ] Add streaming responses.
- [ ] Add prompt versioning, safety checks, usage limits, and model-failure handling.
- Refine Nova's original JARVIS-inspired personality.

**Exit:** A signed-in user can have a reliable streaming conversation across devices.

## Phase 4 — Memory and projects
- [x] Add explicit memory capture and user review API.
- [x] Store account-scoped memory items in PostgreSQL (migration 002).
- [x] Add web UI to explicitly save, review, and delete memories.
- [x] Include saved memories in chat context with instruction-boundary wording.
- [ ] Add semantic retrieval with pgvector.
- Add project workspaces and document ingestion.
- Add memory correction, export, and deletion.

## Phase 5 — Agent and permissions
- [x] Add structured task planning endpoint with schema-validated plans.
- [x] Add web UI task-planning mode with visible tool arguments and approval flags.
- [x] Add typed allowlisted tool registry and risk/approval declarations.
- [x] Enforce that only read-only tools may run automatically; sensitive tools are blocked.
- [x] Add restricted calculator and UTC clock tools.
- [x] Add authenticated, policy-guarded invocation endpoint for allowlisted tools.
- [ ] Add persistent task state machine and background worker queue.
- [ ] Add action-bound approval records, expiry, and audit history.
- [ ] Add policy evaluation and action-bound approvals.
- Add execution logs, retries, cancellation, and recovery.

## Phase 6 — Voice, vision, and integrations
- Add speech-to-text and text-to-speech adapters.
- Implement on-device wake phrase detection for “Nova”.
- Show clear microphone/listening state and provide a disable control.
- Send audio to cloud services only after wake detection or explicit activation.
- Add image/document understanding and scoped integrations.

## Phase 7 — Local compute and clients
- [x] Initial responsive web client foundation (not yet production-ready).
- [x] Research and document the Android local-AI integration path in [ANDROID_LOCAL_AI.md](./ANDROID_LOCAL_AI.md).
- [ ] Check WebGPU support on the target Android browser.
- [ ] Build and test a LiteRT-LM local inference prototype (WebGPU first; native Kotlin CPU fallback).
- [ ] Connect the local inference client to NOVA through a narrow authenticated interface.
- [ ] Build the local worker enrollment protocol.
- Use outbound authenticated connections and revocable device credentials.
- Add job capability matching and cloud fallback.
- Build the production web experience, then desktop and mobile clients.

## Working rules
1. Work in small, reviewable commits.
2. Keep secrets in environment/secret stores, never Git.
3. Add tests with each backend capability.
4. Do not mark a feature complete until its acceptance criteria pass.
5. Prefer a modular monolith until real operational pressure justifies service extraction.

## Phase 8 — Live chat artifacts and generated visuals
- [x] Define product architecture and safety requirements in [LIVE_CHAT_ARTIFACTS.md](./LIVE_CHAT_ARTIFACTS.md).
- [ ] Define versioned, typed artifact schemas and server-side validation.
- [ ] Add artifact events to chat responses and streaming protocol.
- [ ] Build trusted React renderers for lists, collections and tables.
- [ ] Add account-scoped artifact save/edit/refresh/delete.
- [ ] Add a YouTube read-only OAuth connector and paginated subscription retrieval.
- [ ] Build a user-editable YouTube subscriptions dashboard.
- [ ] Add an independent image-generation provider interface after validating a zero-cost local option.

**Exit:** NOVA can turn a natural-language request into a safe, editable artifact inside chat, with external data accessed only through explicit user authorization.
