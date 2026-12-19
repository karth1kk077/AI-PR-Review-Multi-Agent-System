# Multi-Agent PR Review System

This repository contains the project scaffold for a GitHub pull request reviewer with a FastAPI backend and a Next.js dashboard. It defines the package layout and pins dependencies for development.

## Repository layout

| Path | Purpose |
| --- | --- |
| `backend/app/api/` and `github/` | Webhook handling, dashboard routes and GitHub integration |
| `backend/app/agents/` and `workflows/` | Specialist reviews, routing and verification |
| `backend/app/indexing/` and `retrieval/` | Revision-specific repository context |
| `backend/app/tools/` and `sandbox/` | Static analyzer adapters and isolated execution |
| `backend/app/database/`, `workers/` and `backend/migrations/` | Review storage, background jobs and schema changes |
| `backend/tests/` | Unit, integration and contract tests with shared fixtures |
| `frontend/src/` | Next.js routes, reusable components and client utilities |
| `benchmarks/` | Evaluation cases, manifests and results |
| `infrastructure/` | Deployment and sandbox configuration |
| `docs/` | System specification, checklist and design decisions |

Empty directories contain `.gitkeep` files so Git preserves the structure. Application code and runnable services will follow in separate commits.

## Dependency setup

Use Python 3.12 with uv and Node.js 24 with pnpm 10.28.2. Run these commands from the repository root to install the locked dependencies.

```sh
uv sync --project backend --locked --extra release
pnpm --dir frontend install --frozen-lockfile
```

The [environment template](.env.example) lists configuration keys. Keep local credentials in an ignored `.env` file.

See the [implementation plan](plan.md#33-repository-layout), [system specification](docs/Multi-Agent-PR-Review-System.md) and [milestone checklist](docs/checklist.md).
