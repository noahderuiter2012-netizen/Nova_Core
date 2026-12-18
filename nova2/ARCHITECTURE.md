# NOVA 2.0 — Infrastructure Architecture

## 1. Architecture decision

**Cloud-first, with optional local compute.** The hosted system is the source of truth for identity, conversations, memory, tasks, permissions, and audit records. Noah can access it from any supported device. A personal PC may register as an optional worker, but Nova remains available when that PC is offline.

## 2. Initial service choices

| Concern | Initial choice | Responsibility |
|---|---|---|
| Web client | Next.js + TypeScript on Vercel | Responsive web interface |
| API | Python + FastAPI on Render | Core API and orchestration |
| Database | Managed PostgreSQL on Neon | Accounts, conversations, messages, tasks |
| Authentication | Clerk | Hosted sign-in and signed JWTs |
| AI | Configurable OpenAI-compatible provider adapter | Cloud model inference |
| Desktop | Tauri | Desktop shell using the shared web experience |
| Mobile | React Native | Native mobile client |
| Cache / queue | Upstash Redis (later phase) | Rate limits, ephemeral state, job dispatch |
| File storage | Cloudflare R2 (later phase) | Private uploaded/generated files |
| Local compute | Optional enrolled PC worker (later phase) | Explicitly assigned local jobs |

These are initial recommendations, not claims that accounts or services have already been created. Keep integrations behind interfaces so vendors can be changed.

## 3. Logical topology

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
   Clerk JWT         Nova Core         Realtime
   Verification      Orchestrator      Gateway
        |                |
        |        +-------+--------+----------------+
        |        |       |        |                |
        |      Model   Memory   Agent/Tasks      Tools
        |      Router  Service  + Approvals      Adapters
        |        |       |        |                |
        +--------+-------+--------+----------------+
                         |
                Managed PostgreSQL
                         |
             Optional worker queue and storage
                         |
             Optional Local Compute Agent
             (outbound authenticated connection)
```

## 4. Backend implementation

Start as one modular FastAPI application and one worker deployment. Keep module boundaries clear so later extraction is possible.

- `identity`: authenticated principal, account lifecycle, device sessions.
- `policy`: permission evaluation, approval requirements, action scopes.
- `orchestrator`: request lifecycle and subsystem coordination.
- `intelligence`: provider-neutral model interface and model routing.
- `memory`: user-approved memory writes, retrieval, correction, deletion.
- `projects`: isolated project workspaces and knowledge sources.
- `agent`: plans, task state machine, bounded execution.
- `tools`: typed integrations with explicit scopes.
- `realtime`: streaming responses and task updates.
- `audit`: security-relevant event trail.
- `local_compute`: device enrollment, heartbeat, job capability registry.

The current foundation includes FastAPI, async SQLAlchemy models/session management, a PostgreSQL schema migration, Clerk-compatible JWT verification, a configurable OpenAI-compatible chat adapter, and an authenticated conversation endpoint. Managed services still need provisioning and end-to-end configuration.

## 5. Cloud and local-compute trust boundary

The cloud is authoritative. A local compute agent must:
1. Be enrolled by an authenticated user from Nova settings.
2. Receive a revocable device identity and narrowly scoped credentials.
3. Establish an outbound TLS connection; never expose an inbound port on Noah's home network.
4. Advertise only approved capabilities.
5. Receive only explicitly assigned jobs and minimum required input.
6. Return results and health status; never receive unrestricted account credentials.
7. Be disableable from the cloud account immediately.

Local compute is an optimization, not a dependency. If the PC disconnects, Nova remains available and jobs fall back to cloud capacity or wait safely.

## 6. Identity, memory, and data isolation

Every request must resolve to a verified account principal. Every user-owned row and object must be scoped by authenticated user ID; project data additionally carries project ID. The chat endpoint checks conversation ownership before reading or writing messages.

Initial entities:
- `users`, `devices`, `sessions`
- `conversations`, `messages`
- `memories`, `memory_sources`
- `projects`, `project_documents`
- `tasks`, `task_steps`
- `approvals`, `permission_grants`
- `integrations`, `integration_credentials`
- `audit_events`, `local_workers`

Do not store raw provider secrets in application tables. Use managed secrets and encrypt integration tokens at rest. Provide export and deletion workflows before calling memory complete.

## 7. Permission model

Use deny-by-default tool execution. Each tool declares its risk class and required scope. The policy engine checks the authenticated user, grant, requested action, resource, and expiry before execution.

- Internal planning may run without external side effects.
- Read-only retrieval is limited to connected sources and granted scopes.
- External writes, messages, purchases, account changes, and destructive operations require explicit approval.
- Approval records are single-use, action-bound, expiring, and auditable.

The model may propose an action; it cannot grant itself permission or bypass the policy engine.

## 8. Voice architecture and privacy

Nova's target voice is a natural, mature, composed British male voice with clear diction, measured pace, and restrained expressiveness. It must be an original voice, not an imitation of a specific actor or copyrighted character performance.

The wake phrase “Nova” should be detected on-device where supported. The client must show a visible listening indicator and an obvious pause/disable control. Ambient audio is not streamed or stored by default. Audio is sent to cloud speech services only after local wake detection or explicit push-to-talk activation. The user must grant OS microphone permission.

## 9. Reliability and operations

- TLS everywhere; secure sessions and short-lived access tokens.
- Rate limits on authentication, model calls, and tool execution.
- Database backups with tested restore procedures.
- Idempotency keys for retried external actions.
- Timeouts, bounded retries, and dead-letter handling for jobs.
- Structured logs with request IDs; never log API keys or raw credentials.
- Health, readiness, and liveness endpoints.
- Separate development, staging, and production environments.
- CI checks: formatting, linting, type checking, tests, dependency scanning.

## 10. Initial deployment shape

```text
Internet
  |
Web client (Vercel)
  |
API service (Render) ---------------- Managed PostgreSQL (Neon)
  |
Background worker (later) ----------- Redis / object storage (later)
  |
Optional enrolled PC worker (outbound TLS only)
```

Start with one API instance. Add worker capacity and replicas based on measured load, not guesswork.
