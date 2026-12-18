# NOVA 2.0 — Infrastructure Architecture

## 1. Architecture decision

**Cloud-first, with optional local compute.** The hosted system is the source of truth for identity, conversations, memory, tasks, permissions, and audit records. Noah can access it from any supported device. A personal PC may register as an optional worker, but Nova remains available when that PC is offline.

## 2. Logical topology

```text
 Web (Next.js)      Desktop (Tauri)       Mobile (React Native)
       \                  |                    /
        \                 |                   /
         ------ HTTPS / WebSocket ------------
                         |
                Edge / API Gateway
                         |
                  FastAPI API
                         |
        +----------------+----------------+
        |                |                |
   Identity &       Nova Core         Realtime
   Permissions      Orchestrator      Gateway
        |                |
        |        +-------+--------+----------------+
        |        |       |        |                |
        |      Model   Memory   Agent/Tasks      Tools
        |      Router  Service  + Approvals      Adapters
        |        |       |        |                |
        +--------+-------+--------+----------------+
                         |
       PostgreSQL + pgvector | Redis | Object Storage
                         |
               Background Worker Queue
                         |
             Optional Local Compute Agent
             (outbound authenticated connection)
```

## 3. Recommended deployable stack

Keep the first deployment small and managed; avoid Kubernetes until scale justifies it.

| Concern | Initial choice | Notes |
|---|---|---|
| Web client | Next.js + TypeScript | Responsive web app; shared design system |
| Desktop | Tauri | Wrap the web experience; native capabilities added deliberately |
| Mobile | React Native | Native mobile shell using the same API |
| API | Python + FastAPI | Modular monolith first; split services only when necessary |
| AI | Provider adapter interface | Cloud model provider selected by configuration; no provider lock-in |
| Primary database | Managed PostgreSQL | Users, sessions metadata, chats, tasks, approvals, audit |
| Semantic retrieval | pgvector | Embeddings and project/memory retrieval |
| Cache / queue | Managed Redis | Rate limits, ephemeral state, job dispatch |
| File storage | S3-compatible object storage | Private buckets, short-lived signed URLs |
| Background jobs | Separate worker process | Long-running tasks never block API requests |
| Hosting | Managed container platform | Separate API and worker processes; managed secrets |
| Web hosting | Managed Next.js hosting | CDN-backed static assets and server rendering |
| Observability | Structured logs + error tracking | Redact secrets and sensitive content |

The exact vendors can be chosen at deployment time. The architecture must not depend on a single hosting vendor.

## 4. Core backend modules

- `identity`: authenticated principal, account lifecycle, device sessions.
- `policy`: permission evaluation, approval requirements, action scopes.
- `orchestrator`: request lifecycle and subsystem coordination.
- `intelligence`: model adapters, model routing, structured outputs.
- `memory`: user-approved memory writes, retrieval, correction, deletion.
- `projects`: isolated project workspaces and knowledge sources.
- `agent`: plans, task state machine, bounded execution.
- `tools`: typed integrations with explicit scopes.
- `realtime`: streaming responses and task updates.
- `audit`: security-relevant event trail.
- `local_compute`: device enrollment, heartbeat, job capability registry.

Start as one modular FastAPI application and one worker deployment. Keep module boundaries clear so later extraction is possible.

## 5. Cloud and local-compute trust boundary

The cloud is authoritative. A local compute agent must:

1. Be enrolled by an authenticated user from the Nova settings page.
2. Receive a revocable device identity and narrowly scoped credentials.
3. Establish an outbound TLS connection; do not expose an inbound port on Noah's home network.
4. Advertise only approved capabilities (for example, local model inference or a user-selected file-processing task).
5. Receive only explicitly assigned jobs and the minimum required input.
6. Return results and health status; never receive unrestricted account credentials.
7. Be disableable from the cloud account immediately.

Local compute is an optimization, not a dependency. If the PC disconnects, jobs return to the cloud queue or wait safely.

## 6. Identity, memory, and data isolation

Every request must resolve to a verified account principal. Every user-owned row and object must be scoped by `user_id`; project data additionally carries `project_id`. Enforce authorization in the service layer and database policies where supported.

Suggested initial entities:

- `users`, `devices`, `sessions`
- `conversations`, `messages`
- `memories`, `memory_sources`
- `projects`, `project_documents`
- `tasks`, `task_steps`
- `approvals`, `permission_grants`
- `integrations`, `integration_credentials`
- `audit_events`, `local_workers`

Do not store raw provider secrets in application tables. Use a managed secrets store and encrypt integration tokens at rest. Provide export and deletion workflows before calling memory complete.

## 7. Permission model

Use deny-by-default tool execution. Each tool declares its risk class and required scope. The policy engine checks the authenticated user, grant, requested action, resource, and expiry before execution.

- Read-only retrieval: allowed only for connected sources and granted scopes.
- Internal planning: may run without external side effects.
- External writes, messages, purchases, account changes, and destructive operations: require explicit approval.
- Approval records are single-use, action-bound, expiring, and auditable.

The model may propose an action; it cannot grant itself permission or bypass the policy engine.

## 8. Reliability and operations

- TLS everywhere; secure cookies and short-lived access tokens.
- Rate limits on authentication, model calls, and tool execution.
- Database backups with tested restore procedures.
- Idempotency keys for retried external actions.
- Timeouts, bounded retries, and dead-letter handling for jobs.
- Structured logs with request IDs; never log API keys or raw credentials.
- Health, readiness, and liveness endpoints.
- Separate development, staging, and production environments.
- CI checks: formatting, linting, type checking, tests, dependency scanning.

## 9. Initial deployment shape

```text
Internet
  |
Web client (CDN)
  |
API service (2+ replicas when needed) ---- Managed PostgreSQL
  |                                      |
  +---- Redis / queue                    +---- pgvector
  |
Worker service -------------------------- Object storage
  |
Optional enrolled PC worker (outbound TLS only)
```

Start with one API instance and one worker on a managed platform. Add replicas and queue capacity based on measured load, not guesswork.
