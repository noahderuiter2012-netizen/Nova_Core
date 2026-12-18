# NOVA 2.0 — Implementation Plan

## Phase 1 — Foundation (active)

### Implemented in the foundation branch
- [x] Isolated `nova2/` foundation on `nova-2.0-foundation`.
- [x] Cloud-first architecture and optional local-compute trust boundary.
- [x] FastAPI service with liveness/readiness endpoints.
- [x] Async SQLAlchemy database session layer and initial account/conversation/message models.
- [x] Initial PostgreSQL schema migration.
- [x] Clerk-compatible JWT verification boundary using issuer/JWKS validation.
- [x] Provider-independent chat interface with an OpenAI-compatible adapter.
- [x] Authenticated chat endpoint with per-account conversation ownership checks.
- [x] Account-scoped conversation listing and history retrieval endpoints.
- [x] Automatic titles for new conversations and latest-message context selection.
- [x] Capability-status endpoint that reports configuration without exposing secrets.
- [x] Initial responsive React + TypeScript web client with cyan orb, Clerk sign-in, chat, and conversation history.
- [x] Frontend build workflow added to GitHub Actions (execution still needs verification).
- [x] Environment template, Dockerfile, and GitHub Actions workflow.
- [x] Original Nova personality and privacy-aware voice specification.

### Still required before Phase 1 can be called complete
- [ ] Provision managed PostgreSQL and apply the SQL migration.
- [ ] Create Clerk application and configure JWT issuer/JWKS values.
- [ ] Choose an AI provider/model and configure server-side credentials.
- [ ] Run CI to green after the initial lint fix.
- [ ] Add integration tests using a disposable test database and mocked model provider.
- [ ] Verify frontend production build and authenticated frontend-to-backend flow.
- [ ] Provision cloud API hosting and configure secrets.
- [ ] Verify authenticated requests and persistence end-to-end.

### Acceptance criteria
- API starts from documented instructions.
- Health endpoints return expected status.
- CI lint and tests pass.
- No secrets are committed.
- Unauthenticated requests cannot access chat data.
- A user can only access conversations belonging to their authenticated account.
- The service works without Noah's PC being online.

## Phase 2 — Cross-device identity and persistence
- [x] Initial Clerk sign-in integration in the web client.
- [x] Conversation listing and retrieval endpoints.
- [ ] Finish hosted sign-in and account lifecycle configuration.
- [ ] Add device/session management and revocation.
- [ ] Add conversation rename and deletion endpoints.
- Add data export and account deletion workflows.

**Exit:** Noah can sign in from multiple devices and access the same securely scoped conversation history.

## Phase 3 — Intelligence and personality
- Add model configuration and routing.
- Add streaming responses.
- Add prompt versioning, safety checks, usage limits, and model-failure handling.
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
- [x] Add authenticated API for invoking only policy-approved tools.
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
