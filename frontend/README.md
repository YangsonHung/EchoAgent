# Frontend

EchoAgent workbench frontend built with React 19, TanStack Router/Query, Tailwind CSS, Orval-generated API clients, MSW local mocks, and Playwright.

## Quick Start

```bash
pnpm install
pnpm openapi:generate
pnpm dev
```

Open `http://127.0.0.1:4319`.

## Development Modes

### Against the real backend

1. Start the backend API on `http://127.0.0.1:8000`.
2. Regenerate the OpenAPI client from the backend schema.
3. Run the frontend.

```bash
pnpm openapi:export
pnpm openapi:generate
pnpm dev
```

The Vite dev server proxies `/api/*` to `http://127.0.0.1:8000` by default.

### Mock-only local development

Use this mode when you want to work on login, settings, conversations, manual reply, and SSE progress without starting the backend stack.

```bash
pnpm dev:mock
```

MSW handlers in `src/mocks/handlers.ts` emulate:

- email register / login / logout
- `GET /api/v1/users/me`
- agent settings read / update
- conversation list / detail / messages
- manual reply submission rules
- streaming reply progress over SSE

Demo credentials:

- email: `demo@echoagent.ai`
- password: `EchoAgent8`

## Quality Checks

```bash
pnpm test:run
pnpm test:e2e
pnpm build
```

## OpenAPI Workflow

- `pnpm openapi:export`: export the backend FastAPI schema into `./.openapi/schema.json`
- `pnpm openapi:check`: validate the cached schema
- `pnpm openapi:generate`: regenerate Orval clients and models from the local backend schema

The frontend intentionally reads the backend schema from the local repository instead of a remote petstore-style example, so generated clients stay aligned with the actual EchoAgent API surface.

## Current Routes

- `/login`
- `/register`
- `/app`
- `/app/settings`
- `/app/conversations/:conversationId`

## Project Notes

- Add product routes under `src/routes`
- Keep shared runtime logic under `src/lib`
- Keep business mocks under `src/mocks`
- Regenerate the TanStack Router tree with `pnpm routes:generate`
