# NOVA 2.0 — Implementation Plan

## Phase 1 — Foundation (current)

### Deliverables
- [x] Create isolated `nova2/` foundation on a dedicated Git branch.
- [x] Document cloud-first architecture and local-compute trust boundary.
- [x] Add a minimal FastAPI service with liveness/readiness endpoints.
- [x] Add initial tests and environment template.
- [ ] Select hosting, authentication, and model-provider accounts.
- [ ] Add CI and deployment environments.
- [ ] Add managed PostgreSQL and migrations.
- [ ] Implement authentication middleware and account-scoped request context.

### Acceptance criteria
- API starts locally from documented instructions.
- Health endpoints return expected status.
- Tests pass in CI.
- No secrets are committed.
- Unauthenticated requests cannot access user data.
- The service can be deployed without relying on Noah's PC.

## Phase 2 — Identity and persistence

- Integrate a managed identity provider (OIDC/OAuth2; passkeys where supported).
- Add device/session management and revocation.
- Add PostgreSQL migrations and account-scoped repositories.
- Persist conversations and messages.
- Add data export and account deletion design.

**Exit:** Noah can sign in from two devices and see the same persisted conversation history.

## Phase 3 — Intelligence and personality

- Define a provider-neutral model interface.
- Add model configuration and routing.
- Add streaming responses.
- Add NOVA's original JARVIS-inspired voice/personality guide.
- Add prompt versioning, safety checks, usage limits, and model-failure handling.

**Exit:** A signed-in user can have a reliable streaming conversation across devices.

## Phase 4 — Memory and projects

- Add explicit memory capture and user review.
- Add semantic retrieval with pgvector.
- Add project workspaces and document ingestion.
- Add memory correction, export, and deletion.

**Exit:** Nova can retrieve relevant user-approved context without mixing accounts or projects.

## Phase 5 — Agent and permissions

- Add a task state machine and background worker queue.
- Add typed tool registry and risk declarations.
- Add policy evaluation and action-bound approvals.
- Add execution logs, retries, cancellation, and recovery.

**Exit:** Nova can complete bounded tasks and cannot perform gated external actions without approval.

## Phase 6 — Voice, vision, and integrations

- Add speech-to-text and text-to-speech adapters.
- Add image/document understanding.
- Add integrations through scoped OAuth credentials.
- Add tool health and revocation controls.

## Phase 7 — Local compute and clients

- Build the local worker enrollment protocol.
- Use outbound authenticated connections and revocable device credentials.
- Add job capability matching and fallback to cloud.
- Build the production web experience, then desktop and mobile clients.

## Working rules

1. Work in small, reviewable commits.
2. Keep secrets in environment/secret stores, never Git.
3. Add tests with each backend capability.
4. Do not mark a feature complete until its acceptance criteria pass.
5. Prefer a modular monolith until real operational pressure justifies service extraction.
