# Architecture — Wise.Est Hub

Deliberately small. Two services, one database, four agents.

```
┌────────────────┐        HTTP/JSON         ┌─────────────────────┐
│  Frontend      │ ───────────────────────▶ │  Backend (FastAPI)  │
│  Next.js board │ ◀─────────────────────── │  /api/*             │
└────────────────┘                          └──────────┬──────────┘
   (the operator's browser calls the API)              │
                                                        │ SQLAlchemy
                                              ┌─────────▼─────────┐
                                              │  SQLite (hub.db)  │
                                              └─────────▲─────────┘
                                                        │
                                  ┌─────────────────────┴───────────────┐
                                  │  APScheduler — every 30 min          │
                                  │  Scout → Content → Outreach → Proof  │
                                  └──────────────────────────────────────┘
```

## Backend layout (`backend/app`)

- `main.py` — FastAPI app, CORS, lifespan (init DB + start scheduler).
- `db.py` — engine, session, `now_utc()`, `init_db()`.
- `models.py` — the 8 tables: activity, opportunities, proof_gaps, draft_posts,
  draft_outreach, approvals, growth_metrics, settings.
- `serialize.py` — ORM rows → plain dicts (one place).
- `services.py` — read-side logic shared by the homepage and approvals.
- `routers/` — home, opportunities, approvals, proof_gaps, growth, agents.
- `agents/` — scout, content, outreach, proofgap, runner, common.
- `scheduler.py` — background cadence (off in tests via `HUB_ENABLE_SCHEDULER=0`).

## Agent order matters

`runner.run_all()` runs Scout → Content → Outreach → ProofGap because:

- Content and Outreach read the opportunities Scout just stored.
- ProofGap mines claims out of the drafts Content just wrote.

## Why these choices

- **SQLite, not a server DB** — single operator, single file, zero ops.
- **Deterministic generators, not an LLM** — no API key, no network dependency for
  drafting, and output is reproducible. An LLM path can be added later behind a flag.
- **Client-side fetch** — the board is static; the browser calls the API. Keeps the
  frontend a pure presentation layer.

## Environment switches

| Variable | Default | Purpose |
|----------|---------|---------|
| `HUB_ENABLE_SCHEDULER` | `1` | Set `0` to stop background agent runs (tests use this). |
| `HUB_SCOUT_OFFLINE` | unset | Set `1` to skip live network fetches (offline operation / tests). |
| `HUB_AGENT_INTERVAL_MIN` | `30` | Minutes between agent cycles. |
| `HUB_DATA_DIR` | `backend/data` | Where `hub.db` lives. |
| `HUB_FRONTEND_ORIGIN` | `*` | CORS origin allow-list. |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Where the board finds the API. |
| `HUB_GITHUB_REPO` | unset | `owner/name` — enables the real GitHub-stars metric. |
| `HUB_REDDIT_USER` + `HUB_REDDIT_CLIENT_ID` + `HUB_REDDIT_CLIENT_SECRET` | unset | Enables real Reddit-followers metric via a free "script" OAuth app (anonymous reads are blocked by Reddit). |
| `HUB_YOUTUBE_API_KEY` + (`HUB_YOUTUBE_CHANNEL_ID` or `HUB_YOUTUBE_HANDLE`) | unset | Enables real YouTube-subscribers metric via the free Data API v3. |

All three social metrics are **derived** (snapshotted from the real platform each
cycle) and read **0** for a new/empty account — never invented.
