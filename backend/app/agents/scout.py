"""SCOUT — discovers real conversations from public, no-auth sources.

Honesty boundary:
  * Hacker News (Algolia), GitHub, and Reddit have public read APIs needing NO
    credentials. Those sources are GENUINELY REAL.
  * X / Twitter requires a paid API key. It is NOT faked. `fetch_x` returns []
    and records the reason. To go live, wire a real X token.

Network calls and JSON parsing are separated so the parsers can be unit-tested
deterministically without touching the network.
"""
from __future__ import annotations

import os
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.agents.common import KEYWORDS, log_activity, score_text, suggested_action_for

USER_AGENT = "WiseEstHub/0.1 (single-operator research hub)"
TIMEOUT = 12.0
PER_SOURCE_LIMIT = 5


def _get_json(url: str, params: dict[str, Any]) -> Any:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    with httpx.Client(timeout=TIMEOUT, headers=headers, follow_redirects=True) as client:
        resp = client.get(url, params=params)
        resp.raise_for_status()
        return resp.json()


# ----------------------------- pure parsers ------------------------------------
def from_hackernews(payload: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for hit in payload.get("hits", []):
        title = hit.get("title") or hit.get("story_title") or ""
        if not title:
            continue
        oid = str(hit.get("objectID", ""))
        url = hit.get("url") or f"https://news.ycombinator.com/item?id={oid}"
        out.append(_norm("HackerNews", title, url, oid))
    return out


def from_github(payload: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for item in payload.get("items", []):
        title = item.get("title") or ""
        if not title:
            continue
        out.append(_norm("GitHub", title, item.get("html_url", ""), str(item.get("id", ""))))
    return out


def from_reddit(payload: dict[str, Any]) -> list[dict[str, Any]]:
    out = []
    for child in payload.get("data", {}).get("children", []):
        d = child.get("data", {})
        title = d.get("title") or ""
        if not title:
            continue
        url = "https://www.reddit.com" + d.get("permalink", "")
        out.append(_norm("Reddit", title, url, str(d.get("id", ""))))
    return out


def _norm(source: str, title: str, url: str, external_id: str) -> dict[str, Any]:
    score = score_text(title)
    return {
        "source": source,
        "title": title.strip()[:500],
        "url": url,
        "external_id": external_id,
        "reason": "Mentions a signal we track: " + title.strip()[:140],
        "score": score,
        "suggested_action": suggested_action_for(score),
    }


# ----------------------------- live fetchers -----------------------------------
def fetch_hackernews(keyword: str) -> list[dict[str, Any]]:
    payload = _get_json(
        "https://hn.algolia.com/api/v1/search",
        {"query": keyword, "tags": "(story,comment)", "hitsPerPage": PER_SOURCE_LIMIT},
    )
    return from_hackernews(payload)


def fetch_github(keyword: str) -> list[dict[str, Any]]:
    payload = _get_json(
        "https://api.github.com/search/issues",
        {"q": keyword, "per_page": PER_SOURCE_LIMIT, "sort": "updated"},
    )
    return from_github(payload)


def fetch_reddit(keyword: str) -> list[dict[str, Any]]:
    payload = _get_json(
        "https://www.reddit.com/search.json",
        {"q": keyword, "limit": PER_SOURCE_LIMIT, "sort": "new"},
    )
    return from_reddit(payload)


# NOTE on X / Twitter: it is deliberately NOT a Scout source. Its search API is
# paid and requires a token, so there is no honest no-credential code path. Rather
# than ship a fake one, X is simply excluded here. To add it later, write a real
# fetch_x(keyword) that calls the authenticated endpoint and register it below.
SOURCES = {
    "HackerNews": fetch_hackernews,
    "GitHub": fetch_github,
    "Reddit": fetch_reddit,
}


# ----------------------------- orchestration -----------------------------------
def _exists(db: Session, source: str, external_id: str) -> bool:
    if not external_id:
        return False
    return db.scalar(
        select(models.Opportunity.id).where(
            models.Opportunity.source == source,
            models.Opportunity.external_id == external_id,
        )
    ) is not None


def store_opportunities(db: Session, rows: list[dict[str, Any]]) -> int:
    """Insert new, non-duplicate opportunities. Returns count actually created."""
    created = 0
    seen: set[tuple[str, str]] = set()
    for r in rows:
        key = (r["source"], r["external_id"])
        if key in seen or _exists(db, r["source"], r["external_id"]):
            continue
        seen.add(key)
        db.add(
            models.Opportunity(
                title=r["title"],
                source=r["source"],
                url=r["url"],
                reason=r["reason"],
                score=r["score"],
                suggested_action=r["suggested_action"],
                external_id=r["external_id"],
            )
        )
        created += 1
    return created


def run_scout(db: Session, keywords: list[str] | None = None) -> dict[str, Any]:
    """Run all live sources across all keywords. One failing source never kills the run."""
    keywords = keywords or KEYWORDS
    all_rows: list[dict[str, Any]] = []
    errors: list[str] = []
    offline = os.environ.get("HUB_SCOUT_OFFLINE") == "1"

    if offline:
        log_activity(db, "system", "Scout offline mode — live sources not queried")
    else:
        for source_name, fetch in SOURCES.items():
            for kw in keywords:
                try:
                    all_rows.extend(fetch(kw))
                except Exception as exc:  # network/ratelimit/parse — log, keep going
                    errors.append(f"{source_name}:{kw}: {exc}")

    # X is excluded by design (paid credential required); note it honestly, once.
    log_activity(db, "system", "Scout: X source inactive — requires a paid API credential")

    created = store_opportunities(db, all_rows)
    if created:
        log_activity(db, "scout", f"Scout found {created} new opportunit{'y' if created == 1 else 'ies'}")
    else:
        log_activity(db, "scout", "Scout ran — no new opportunities this pass")
    if errors:
        log_activity(db, "system", f"Scout: {len(errors)} source call(s) failed (rate limit or offline)")
    db.commit()
    return {"created": created, "errors": errors}
