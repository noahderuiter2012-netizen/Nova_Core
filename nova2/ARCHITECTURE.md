# NOVA 2.0 — Infrastructure Architecture

## 1. Product architecture

**One central NOVA intelligence, supported by specialised agents and tools.** The user communicates with one assistant. NOVA plans work, delegates bounded tasks to specialist agents, checks their results, and presents one coherent response.

The platform is designed cloud-first so the user's phone is primarily an interface rather than the machine running the main AI model. Optional local compute may be enrolled later, but it must never be required for core availability.

## 2. Current implementation (verified in repository)

| Layer | Current implementation | Status |
|---|---|---|
| Web client | React + TypeScript + Vite | Implemented; deployment configuration exists |
| Static preview | GitHub Pages workflow | Workflow exists; verify current deployment separately |
| API | Python + FastAPI | Implemented |
| Database access | SQLAlchemy async + PostgreSQL migrations | Implemented; database not provisioned/configured |
| Authentication | Clerk-compatible JWT/JWKS verification | Code implemented; hosted app not configured |
| AI adapter | OpenAI-compatible provider interface | Implemented |
| AI providers | Ollama, compatible endpoints, Cloudflare Workers AI adapter | Adapters exist; no hosted provider is assumed configured |
| Chat | Authenticated API + SSE streaming | Implemented |
| Memory | Explicit account-scoped memory API | Implemented |
| Planning/tools | Structured task planning and guarded tool registry | Initial implementation |
| Background jobs | Persistent worker/queue | Not implemented |
| Voice/vision | Client and provider integrations | Not implemented |

Do not treat code support as proof that an external account, model, quota, deployment, or integration is configured.

## 3. Zero-cost deployment policy

The project budget is €0. Every external service must be checked for:
- Current free-tier eligibility and usage quotas.
- Whether a payment method is required.
- Whether usage can automatically incur charges.
- Age and account eligibility requirements.
- Data retention, privacy, and service limitations.

Do not add a payment method, enable a paid plan, or create a billable resource. If a service cannot be verified as zero-cost, keep it unconfigured and identify an alternative.

Vendor choices remain behind interfaces wherever practical. The existing repository is the source of truth; do not replace the current React/Vite client with a different framework merely to match an earlier proposal.

## 4. Logical topology

```text
 Android / Browser / Desktop (future clients)
                  |
             HTTPS / SSE
                  |
        React + TypeScript client
                  |
            FastAPI API
                  |
      +-----------+-----------+----------------+
      |           |           |                |
  Identity     NOVA Core   Intelligence      Memory
  / Policy   Orchestrator  / Model Router   / Projects
                  |
          Agent and Task System
                  |
        Typed, scoped Tool Adapters
                  |
       PostgreSQL + private storage
                  |
        Background worker (future)
                  |
       Optional enrolled local worker
```

## 5. Backend module boundaries

Start with one modular FastAPI application. Keep module boundaries clear so components can be separated later only when operational needs justify it.

- `identity`: authenticated principal and account lifecycle.
- `policy`: permission evaluation, approval requirements, action scopes.
- `orchestrator`: request lifecycle and subsystem coordination.
- `intelligence`: provider-neutral model interface and model routing.
- `memory`: user-approved memory writes, retrieval, correction, and deletion.
- `projects`: isolated project workspaces and knowledge sources.
- `agents`: specialist agents, plans, task state, and bounded execution.
- `tools`: typed integrations with explicit scopes.
- `realtime`: streaming responses and task updates.
- `audit`: security-relevant event trail.
- `local_compute`: device enrollment, heartbeat, and job capability registry.

## 6. Cloud and local-compute trust boundary

The cloud is authoritative. A future local compute agent must:
1. Be enrolled by an authenticated user.
2. Receive a revocable device identity and narrowly scoped credentials.
3. Establish an outbound TLS connection; never expose an inbound port on the user's home network.
4. Advertise only approved capabilities.
5. Receive only explicitly assigned jobs and minimum required input.
6. Return results and health status; never receive unrestricted account credentials.
7. Be disableable from the cloud account immediately.

Local compute is an optimization, not a dependency. If a PC disconnects, NOVA remains available where cloud resources permit, or safely queues/pauses the affected work.

## 7. Identity, memory, and data isolation

Every request must resolve to a verified account principal. Every user-owned row and object must be scoped by authenticated user ID; project data additionally carries project ID. The chat endpoint checks conversation ownership before reading or writing messages.

Planned entities include:
- `users`, `devices`, `sessions`
- `conversations`, `messages`
- `memories`, `memory_sources`
- `projects`, `project_documents`
- `tasks`, `task_steps`
- `approvals`, `permission_grants`
- `integrations`, `integration_credentials`
- `audit_events`, `local_workers`

Do not store raw provider secrets in application tables. Use managed secrets and encrypt integration tokens at rest. Provide export and deletion workflows before describing memory as complete.

## 8. Permission model

Use deny-by-default tool execution. Each tool declares its risk class and required scope. The policy engine checks the authenticated user, grant, requested action, resource, and expiry before execution.

- Internal planning may run without external side effects.
- Read-only retrieval is limited to connected sources and granted scopes.
- External writes, messages, purchases, account changes, and destructive operations require explicit approval.
- Approval records must be single-use, action-bound, expiring, and auditable.

The model may propose an action; it cannot grant itself permission or bypass the policy engine.

## 9. Voice architecture and privacy

Target voice: natural, mature, composed British male voice with clear diction, measured pace, and restrained expressiveness. The wake phrase “Nova” should be detected on-device where supported. The client must show a visible listening indicator and an obvious pause/disable control. Ambient audio is not streamed or stored by default. Audio is sent to speech services only after local wake detection or explicit activation and OS permission.

## 10. Reliability and operations

- TLS everywhere; secure sessions and short-lived access tokens.
- Rate limits on authentication, model calls, and tool execution.
- Database backups with tested restore procedures.
- Idempotency keys for retried external actions.
- Timeouts, bounded retries, and dead-letter handling for jobs.
- Structured logs with request IDs; never log API keys or raw credentials.
- Liveness and real dependency-readiness endpoints.
- Separate development, staging, and production environments.
- CI checks: formatting, linting, type checking, and tests.

## 11. Deployment sequence

1. Verify a genuinely zero-cost database and apply migrations.
2. Configure hosted authentication and test JWT verification.
3. Select a model provider only after verifying current free usage and billing limits.
4. Deploy the FastAPI API to a verified zero-cost host.
5. Configure the web client with the deployed API origin.
6. Publish and test authenticated streaming chat from Android.
7. Add background workers and further services only when the free budget and technical need allow them.

A free-tier service may sleep, impose quotas, or change its terms. Do not promise 24/7 execution until the selected infrastructure demonstrably supports it.
