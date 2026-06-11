# X-Agent React Frontend

React + TypeScript + Tailwind CSS implementation of the X-Agent Command Desk (feature parity with legacy SPA).

## Setup

```bash
cd frontend
node --version  # should be Node 18.18+, 20.x, or 22.12+
npm install
npm run dev
```

If your shell uses the old system Node 12, the npm scripts automatically look
for Cursor's bundled Node 20 under `~/.cursor-server/bin/linux-x64/*/node`.

## Build For FastAPI

```bash
cd frontend
npm run build
```

Output: `src/xagent/web/static/react`

When the React build exists, FastAPI serves it as the default SPA at `/`.
Legacy vanilla UI remains at `src/xagent/web/static/index.html` as fallback when React is not built.

## Routes (hash)

| Route | Page |
|-------|------|
| `#/launch` | Mission Control |
| `#/dashboard` | Command Center |
| `#/projects` | Projects list |
| `#/projects/new` | Create Run wizard |
| `#/runs/{id}?tab=…` | Run Workbench |
| `#/data` | Data Vault |
| `#/model-zoo` | Model Foundry |
| `#/settings` | Settings |

Workbench tabs: `overview`, `experiments`, `review`, `artifacts`, `logs`, `traces`
