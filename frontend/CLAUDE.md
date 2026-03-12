# CLAUDE.md

Claude Code guidance for the EchoAgent frontend.

## Tech Stack

React 19 + TypeScript + Vite + TanStack Router/Query + Tailwind CSS + Orval (OpenAPI client) + MSW (mocks) + Playwright (E2E)

## Key Commands

```bash
pnpm install              # Install dependencies
pnpm dev                  # Start dev server (proxies /api to localhost:8000)
pnpm dev:mock             # Start with MSW mocks (no backend needed)
pnpm openapi:generate     # Generate API client from backend OpenAPI
pnpm test:run             # Run unit tests
pnpm test:e2e             # Run Playwright E2E tests
pnpm build                # Production build
```

## Working Rules

- Use `pnpm` for all commands.
- Do not edit generated files: `src/routeTree.gen.ts`, `src/lib/api/generated/**`.
- After backend API changes, run `pnpm openapi:generate` to regenerate the client.
- After route changes, run `pnpm routes:generate`.

## Directory Structure

| Path | Purpose |
|------|---------|
| `src/routes/` | TanStack Router pages (auth-protected under `app.*`) |
| `src/components/workbench/` | Core workbench components |
| `src/lib/auth.tsx` | Auth context |
| `src/lib/sse.ts` | SSE client with reconnect |
| `src/lib/api/sdk.ts` | Business-friendly API wrapper |
| `src/mocks/handlers.ts` | MSW handlers for dev:mock mode |

## Mock Mode

Demo account: `demo@echoagent.ai` / `EchoAgent8`

Mock covers: auth, user, agent settings, conversations, messages, SSE stream demo.
