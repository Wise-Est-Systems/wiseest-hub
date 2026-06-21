"""Real adoption numbers, snapshotted once per agent cycle.

Currently: GitHub repo stars (a real, free adoption signal readable with no extra
credential). Set HUB_GITHUB_REPO=owner/name to enable. A brand-new repo honestly
reads 0 — the number is whatever GitHub actually reports, never invented.
"""
from __future__ import annotations

import os
from typing import Any

import httpx
from sqlalchemy.orm import Session

from app import models
from app.agents.common import log_activity

TIMEOUT = 10.0
USER_AGENT = "WiseEstHub/0.1 (single-operator research hub)"


def fetch_github_stars(repo: str) -> int:
    """Return the live stargazer count for owner/name. Raises on network error."""
    headers = {"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"}
    with httpx.Client(timeout=TIMEOUT, headers=headers, follow_redirects=True) as client:
        resp = client.get(f"https://api.github.com/repos/{repo}")
        resp.raise_for_status()
        return int(resp.json().get("stargazers_count", 0))


def run_metrics(db: Session) -> dict[str, Any]:
    repo = os.environ.get("HUB_GITHUB_REPO", "").strip()
    if not repo or os.environ.get("HUB_SCOUT_OFFLINE") == "1":
        return {"stars": None}
    try:
        stars = fetch_github_stars(repo)
    except Exception as exc:
        log_activity(db, "system", f"Metrics: could not read GitHub stars ({exc})")
        db.commit()
        return {"stars": None}
    db.add(models.GrowthMetric(metric="stars", value=stars, source="derived"))
    log_activity(db, "system", f"Metrics: {repo} has {stars} GitHub star(s)")
    db.commit()
    return {"stars": stars}
