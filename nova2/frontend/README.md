# NOVA Web

Responsive NOVA 2.0 web client built with React, TypeScript, and Vite.

## Run locally

1. Install Node.js 20 or newer.
2. Copy `.env.example` to `.env.local`.
3. Create a Clerk application and set `VITE_CLERK_PUBLISHABLE_KEY`.
4. Set `VITE_NOVA_API_URL` to the NOVA backend API base URL.
5. From this folder, run:

```bash
npm install
npm run dev
```

The backend must be running and configured with the matching Clerk issuer/JWKS settings. The frontend never contains a model-provider API key; provider credentials belong only on the backend.

## Current functionality

- Minimal dark interface with the cyan NOVA orb.
- Responsive desktop/mobile layout and reduced-motion support.
- Clerk sign-in and account session.
- Send messages to the authenticated NOVA chat API.
- Load recent conversations and reopen their message history.
- Switch to task-planning mode to request a structured, validated plan (plans do not execute actions).
- View, explicitly save, and delete account-scoped memory items.
- Preview shell when Clerk is not configured.

Voice capture, tool execution, project management, and live deployment are not implemented yet.


## Guardian workspace

The signed-in web client includes a Guardian workspace for submitting suspicious message text and an optional public domain for preliminary AI triage. The result is clearly marked as not independently verified. It does not browse to submitted domains or submit reports.
