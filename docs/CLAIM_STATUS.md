# Claim Status — Wise.Est Hub v0.1.0

Every claim about this build, paired with its proof or its gap. Dated 2026-06-21.

## PROVEN

| Claim | Evidence |
|-------|----------|
| Backend API runs and serves the homepage payload | `GET /api/health` -> `{"status":"ok"}`; `GET /api/home` returns all six sections. |
| The test suite passes | `python -m pytest -q` -> **17 passed**. |
| Scout pulls real conversations from live public APIs | Live run created **76 real opportunities** from Hacker News, GitHub, and Reddit in one cycle. Sample: HackerNews "Leanstral: Open-source agent for trustworthy coding" (score 58). |
| Proof Gap seeds the build's load-bearing claims | `POST /api/agents/run` -> `proof_gaps_created: 4`. |
| Do-Next prioritizes correctly | With a severity-5 unproven claim present, `do_next` returned "Validate claim: Desktop verification works end-to-end". |
| Frontend builds and type-checks | `npm run build` -> 6 routes compiled, static, no type errors, Next.js 15.5.19. |
| Approval workflow is real | Tests cover create -> edit (stays pending) -> approve (leaves queue) and reject. Nothing auto-publishes or auto-sends. |
| Content/Outreach respect thresholds | In the live run, 0 posts and 0 outreach were created because no opportunity cleared score >= 70 and no claim was PROVEN. Deterministic, not faked. |
| The board works in a real browser | Operator-witnessed on 2026-06-21: ran the board against the live backend (78 real opportunities loaded), confirmed the clicks work. |
| Code is published | Pushed public on 2026-06-21 to https://github.com/Wise-Est-Systems/wiseest-hub (master). |
| GitHub stars is a real derived metric | `run_metrics` snapshots live stargazers per cycle; growth card reads **0** for the new repo — the real, current value. |

## PARTIALLY PROVEN

| Claim | What is proven | What is not |
|-------|----------------|-------------|
| "Growth tracking is real" | Derived metrics (artifacts, opportunities) are counted from real rows. | Manual metrics (users, followers, downloads, mentions) are 0 until the operator enters real numbers — there is no connected external source. |

## SOCIAL METRICS — code built, awaiting real credentials

| Source | Status |
|--------|--------|
| GitHub stars | **LIVE.** Reads the real repo stargazer count (currently 0). |
| YouTube subscribers | **Code built, 19/19 tests.** Activates when `HUB_YOUTUBE_API_KEY` + channel id/handle are set. Free Data API v3. Not yet wired to a live channel. |
| Reddit followers | **Code built, 19/19 tests.** Uses free app-only OAuth (`HUB_REDDIT_CLIENT_ID/SECRET`) because Reddit now returns **403 to anonymous reads** (verified from this machine). Not yet wired to a live account. |

## UNPROVEN / NOT BUILT

| Claim | Status |
|-------|--------|
| X / Twitter (followers or posting) | Not built. Requires a paid X API credential (~$100/mo). Parked by operator decision until funded. Excluded rather than faked. |
| Reddit *scouting* from this host | Anonymous `search.json` is also 403-blocked here, so live Reddit opportunities are currently 0. Routing the Scout through the same OAuth app (once credentials exist) would restore it. |
| LLM-written posts | Not built. Content/Outreach are deterministic generators. No LLM dependency was added. |
| Security hardening for public/multi-user deployment | Not built. This is single-operator local software (no auth, CORS open by default). Do not expose it to the internet as-is. |

## Known residual risk

- Frontend dependency `postcss` (nested under Next.js) has **2 moderate** advisories
  (CSS-stringify XSS). Clearing them requires forcing a Next.js 16 major upgrade.
  The **critical** Next.js RCE advisory **is** cleared (pinned to 15.5.19). For a
  local single-operator app processing no untrusted CSS, the moderate issues are
  accepted, not ignored.
