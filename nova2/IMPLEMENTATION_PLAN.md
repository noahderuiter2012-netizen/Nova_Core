# NOVA 2.0 — Implementation Plan

## Phase 1 — Foundation (active)

### Implemented in the foundation branch
- [x] Isolated `nova2/` foundation on `nova-2.0-foundation`.
- [x] Local-first AI configuration; hosted providers remain disabled unless explicitly enabled.
- [x] OpenAI-compatible adapter for Ollama, compatible providers, and Cloudflare Workers AI.
- [x] FastAPI service with liveness, readiness, and capability endpoints.
- [x] Readiness checks actual database connectivity; missing/unavailable database returns HTTP 503.
- [x] Database is no longer silently treated as configured when no `DATABASE_URL` is supplied.
- [x] Async SQLAlchemy database session layer and account/conversation/message models.
- [x] PostgreSQL schema migrations for core data and explicit memories.
- [x] Clerk-compatible JWT verification boundary using issuer/JWKS validation.
- [x] Authenticated chat endpoint with per-account conversation ownership checks.
- [x] Account-scoped conversation listing and history retrieval endpoints.
- [x] Automatic titles for new conversations and latest-message context selection.
- [x] Capability-status endpoint reports configuration without exposing credentials.
- [x] Responsive React + TypeScript web client with cyan orb, sign-in integration, chat, and conversation history.
- [x] Server-sent-event streaming responses in backend and frontend.
- [x] Explicit account-scoped memory capture, review, and deletion.
- [x] Structured task planning and a typed, policy-guarded tool registry.
- [x] Environment template, Dockerfile, and GitHub Actions workflows.
- [x] Original NOVA personality and privacy-aware voice specification.

### Still required before Phase 1 can be called complete
- [ ] Select and verify a genuinely zero-cost cloud AI option; do not activate any paid service.
- [ ] Provision a zero-cost database and apply SQL migrations.
- [ ] Configure and verify hosted sign-in.
- [ ] Deploy the API to a verified zero-cost host with secrets configured safely.
- [ ] Configure the frontend to use the deployed API and publish it.
- [ ] Add integration tests using a disposable test database and mocked model provider.
- [ ] Verify authenticated chat, streaming, conversation history, and memory persistence end-to-end from Android.
- [ ] Confirm the service remains within free-tier quotas and cannot incur charges.

### Acceptance criteria
- API starts from documented instructions.
- Liveness reports process health; readiness reports real database connectivity.
- CI lint and tests pass on the final Phase 1 commit.
- No secrets are committed or exposed to the browser.
- Unauthenticated requests cannot access account data.
- A user can only access conversations and memories belonging to their account.
- Streaming chat works against the selected model provider.
- Persistent conversations survive a client restart.
- The deployed system is usable from the user's Android phone.
- All selected services are verified to remain within the €0 budget.

## Phase 2 — Cross-device identity and persistence
- [x] Initial sign-in integration in the web client.
- [x] Conversation listing and retrieval endpoints.
- [ ] Finish hosted sign-in and account lifecycle configuration.
- [ ] Add device/session management and revocation.
- [ ] Add conversation rename and deletion endpoints.
- [ ] Add data export and account deletion workflows.

**Exit:** The user can sign in from multiple devices and access the same securely scoped conversation history.

## Phase 3 — Intelligence and personality
- [x] Configurable local-first model connection.
- [x] Streaming responses.
- [ ] Add prompt versioning, safety checks, usage limits, and model-failure handling.
- [ ] Add provider/model routing and verified fallback behaviour.
- [ ] Refine NOVA's original personality using tested prompts.

**Exit:** A signed-in user can have a reliable streaming conversation across devices.

## Phase 4 — Memory and projects
- [x] Add explicit memory capture and user review API.
- [x] Store account-scoped memory items in PostgreSQL (migration 002).
- [x] Add web UI to explicitly save, review, and delete memories.
- [x] Include saved memories in chat context with instruction-boundary wording.
- [ ] Add semantic retrieval with pgvector.
- [ ] Add project workspaces and document ingestion.
- [ ] Add memory correction, export, and deletion.

## Phase 5 — Agent and permissions
- [x] Add structured task planning endpoint with schema-validated plans.
- [x] Add web UI task-planning mode with visible tool arguments and approval flags.
- [x] Add typed allowlisted tool registry and risk/approval declarations.
- [x] Enforce that only read-only tools may run automatically; sensitive tools are blocked.
- [x] Add restricted calculator and UTC clock tools.
- [x] Add authenticated, policy-guarded invocation endpoint for allowlisted tools.
- [x] Add an initial Guardian triage endpoint for user-submitted message text and optional public domains.\n- [x] Store Guardian cases with authenticated account scoping and allow users to delete their cases.\n- [x] Add a Guardian workspace to the React client.\n- [ ] Add trusted threat-intelligence source adapters and independently corroborated evidence retrieval.\n- [ ] Add persistent task state machine and background worker queue.
- [ ] Add action-bound approval records, expiry, and audit history.
- [ ] Add policy evaluation and action-bound approvals.
- [ ] Add execution logs, retries, cancellation, and recovery.

## Phase 6 — Voice, vision, and integrations
- [ ] Add speech-to-text and text-to-speech adapters.
- [ ] Implement on-device wake phrase detection for “Nova”.
- [ ] Show clear microphone/listening state and provide a disable control.
- [ ] Send audio to cloud services only after wake detection or explicit activation.
- [ ] Add image/document understanding and scoped integrations.

## Phase 7 — Local compute and clients
- [x] Initial responsive web client foundation (not yet production-ready).
- [x] Research and document the Android local-AI integration path in [ANDROID_LOCAL_AI.md](./ANDROID_LOCAL_AI.md).
- [ ] Check WebGPU support on the target Android browser.
- [ ] Build and test a LiteRT-LM local inference prototype (WebGPU first; native Kotlin CPU fallback).
- [ ] Connect local inference through a narrow authenticated interface.
- [ ] Build the local worker enrollment protocol with outbound authenticated connections and revocable device credentials.
- [ ] Add job capability matching and cloud fallback.
- [ ] Build the production web experience, then desktop and mobile clients.

## Working rules
1. Work in small, reviewable commits.
2. Keep secrets in environment/secret stores, never Git.
3. Add tests with each backend capability.
4. Do not mark a feature complete until its acceptance criteria pass.
5. Prefer a modular monolith until real operational pressure justifies service extraction.
6. Never enable a paid plan or resource without explicit approval.
7. Do not describe a provider, model, or deployment as free until its current limits and billing behaviour are verified.

## Guardian capability — first increment\n\nThe first Guardian increment is deliberately limited to user-submitted material. It provides structured AI triage, a private case history, and case deletion. It does not visit submitted domains, fetch live reputation data, scan networks, inspect files, or submit reports. Every assessment is marked not independently verified. The next increment must add approved read-only threat-intelligence feeds, provenance, source freshness, and corroboration before describing any result as verified.\n\n## Phase 8 — Live chat artifacts and generated visuals
- [x] Define product architecture and safety requirements in [LIVE_CHAT_ARTIFACTS.md](./LIVE_CHAT_ARTIFACTS.md).
- [ ] Define versioned, typed artifact schemas and server-side validation.
- [ ] Add artifact events to chat responses and streaming protocol.
- [ ] Build trusted React renderers for lists, collections and tables.
- [ ] Add account-scoped artifact save/edit/refresh/delete.
- [ ] Add a YouTube read-only OAuth connector and paginated subscription retrieval.
- [ ] Build a user-editable YouTube subscriptions dashboard.
- [ ] Add an independent image-generation provider interface after validating a zero-cost option.

**Exit:** NOVA can turn a natural-language request into a safe, editable artifact inside chat, with external data accessed only through explicit user authorization.
