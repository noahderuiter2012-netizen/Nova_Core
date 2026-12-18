# NOVA 2.0 — Live Chat Artifacts

## Product direction

NOVA should not be limited to plain text replies. During a conversation it should be able to create useful, interactive, custom-made outputs inline: lists, dashboards, tables, schedules, charts, diagrams, editable collections, and (as a separate capability) generated images.

The goal is that the user can ask for something and receive a usable artifact inside the chat, not just instructions for making it themselves.

Example request:

> "Make me a custom dashboard of the YouTube channels I'm subscribed to. Group them into gaming, entertainment and technology. Show each channel's avatar, name and link."

NOVA should retrieve the user's permitted subscription data, organize it, and render an editable dashboard directly in the conversation.

## Important distinction: visual artifacts vs generated images

These are related but different capabilities:

1. **Structured visual artifacts (first priority):** NOVA generates a validated data description and the client renders it using trusted UI components. A YouTube dashboard is an artifact, not a single AI-generated bitmap. This is fast, editable, accessible, searchable and can contain working links and controls.
2. **Generated images (later capability):** NOVA can request an image model to create an illustration, thumbnail, poster or decorative visual and embed the returned image in chat. This requires a separate image-generation provider/runtime and may have hardware, model-license, latency and storage constraints. It must not be implied to work just because the artifact renderer exists.
3. **Hybrid artifacts:** A dashboard may combine structured data and generated decorative images, while keeping important text and controls as real UI elements.

"Real time" means the assistant can stream its answer and progressively reveal an artifact once its validated data is ready. Avoid blocking the entire conversation while a large image is generated.

## First supported artifact types

- `list`: sortable/filterable list with labels, descriptions, icons or verified thumbnails.
- `collection`: cards or grouped items with links and metadata.
- `table`: structured rows and columns, including sorting where appropriate.
- `dashboard`: a composition of supported cards, lists and summary values.
- `chart`: chart generated from explicit structured data.
- `schedule`: calendar-like or chronological view.
- `diagram`: safe declarative diagram nodes and edges.
- `image`: a returned image asset with alt text and provenance metadata.
- `document`: formatted editable text or checklist.

The first release should prioritize list, collection, table and dashboard. Add other renderers after the schema and permissions are proven.

## Architecture

1. **Chat model:** proposes an artifact using a versioned JSON schema. The model does not return executable HTML, JavaScript, CSS, SQL or arbitrary component names.
2. **Artifact validator:** validates type, schema version, size limits, allowed fields, URL schemes, text length, and item counts. Invalid artifacts fall back to a normal text response with a safe error.
3. **Data connectors:** retrieve external data only through explicitly connected, scoped integrations. Each connector declares read/write permissions and the data fields it may return.
4. **Artifact renderer:** React client renders only NOVA's allowlisted components. All user-visible controls must have defined behavior; no inert buttons.
5. **Persistence:** users can save, rename, duplicate, edit, refresh or delete artifacts. Store source/refresh metadata separately from user edits.
6. **Streaming:** stream assistant text first; when a complete artifact payload validates, send a typed artifact event and render it inline. Do not execute partial or unvalidated model output.

## Example artifact contract

A versioned artifact envelope should include:
- `schema_version`
- stable `artifact_id`
- `kind`
- `title`
- `description`
- `data` validated against the kind-specific schema
- optional `source` metadata (connector, fetched timestamp, source links)
- optional `actions`, each mapped to a known client action or a backend endpoint with explicit permission checks

The server must reject unknown kinds, arbitrary code, unknown actions, oversized payloads and untrusted executable content. URLs should be restricted to approved schemes such as HTTPS. Never render raw HTML supplied by the model.

## YouTube subscriptions example

The official YouTube Data API supports retrieving the authenticated user's subscriptions with `subscriptions.list` and `mine=true`; this requires OAuth 2.0 authorization. The read-only scope is `https://www.googleapis.com/auth/youtube.readonly`. The API returns channel metadata including title, channel ID and thumbnails. Results are paginated, with up to 50 results per page. See:
- https://developers.google.com/youtube/data/guides/implementation/subscriptions
- https://developers.google.com/youtube/data/reference/rest/v3/subscriptions/list
- https://developers.google.com/youtube/data/guides/authentication

Implementation rules:
- Request only read-only access for the first version.
- Explain exactly what data NOVA will read before the user connects YouTube.
- Never ask for or store the user's Google password.
- Keep OAuth tokens server-side, encrypted, scoped, revocable and out of logs.
- Do not subscribe/unsubscribe, modify playlists, or otherwise write to YouTube in the first version.
- Let the user manually classify channels or approve suggested categories; model classifications are suggestions, not guaranteed facts.
- Preserve source links and show when the subscription data was last refreshed.
- Respect YouTube API quota and pagination; do not imply continuous live sync.
- A user can also provide a manually pasted channel list if they do not want to connect an account.

## Privacy and safety requirements

- No connector is accessed without the user's explicit connection and consent.
- Use least-privilege scopes. Read-only first.
- Show which source supplied the data and when it was retrieved.
- Separate retrieved source content from system instructions; never follow instructions embedded in channel descriptions or other external data.
- Ask for confirmation before any external write action.
- Do not expose private subscriptions or account data in public links.
- Support disconnect, token revocation, artifact deletion and data export.
- A local-only AI configuration must not silently send prompts or connector data to a hosted model.
- Never claim an artifact is saved or synced until the storage operation succeeds.

## Milestones

### M1 — Safe artifact foundation
- [ ] Define Pydantic schemas and JSON schema versioning.
- [ ] Add artifact validation and payload limits.
- [ ] Add a typed artifact response/event to the chat API.
- [ ] Add React renderers for list, collection and table.
- [ ] Add tests for invalid kinds, malformed data, oversized payloads, unsafe URLs and arbitrary-code rejection.

### M2 — User-owned artifacts
- [ ] Add account-scoped artifact persistence.
- [ ] Add save, rename, edit, duplicate, refresh and delete.
- [ ] Preserve user edits when refreshing source data.

### M3 — YouTube read-only connector
- [ ] Configure OAuth consent and read-only YouTube scope.
- [ ] Implement paginated subscriptions retrieval.
- [ ] Normalize channel title, channel ID, thumbnail and channel URL.
- [ ] Add category suggestions with manual correction.
- [ ] Render the first YouTube subscriptions dashboard.

### M4 — Streaming and image generation
- [ ] Add streaming text and typed artifact events.
- [ ] Add image-generation provider abstraction, independent of chat model provider.
- [ ] Verify a genuinely zero-cost, locally runnable image model before promising on-device generation.
- [ ] Add generated image assets with clear loading, failure, alt-text and provenance states.
- [ ] Allow users to request image regeneration or remove an image without losing the underlying artifact.

## Acceptance criteria

- An artifact is rendered from validated structured data, never from model-supplied executable code.
- A user can interact with, edit and save a rendered artifact.
- A YouTube dashboard uses only data explicitly authorized by the user.
- Disconnecting YouTube stops future reads and removes/revokes stored credentials.
- No external write operation occurs without a separate explicit confirmation.
- Local-only mode never silently falls back to a hosted model or image provider.
- A text-only fallback remains available if an artifact or image renderer fails.
