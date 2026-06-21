"""Real adoption numbers, snapshotted once per agent cycle.

Free sources only. Each source activates when its env var(s) are set; otherwise it
is silently skipped. Numbers are whatever the platform actually reports — never
invented. A brand-new account honestly reads 0.

  GitHub stars        HUB_GITHUB_REPO=owner/name
  Reddit followers    HUB_REDDIT_USER=username, HUB_REDDIT_CLIENT_ID, HUB_REDDIT_CLIENT_SECRET
                      (Reddit blocks anonymous reads now, so a free "script" app is required)
  YouTube subscribers HUB_YOUTUBE_API_KEY=... plus HUB_YOUTUBE_CHANNEL_ID=UC...
                      (or HUB_YOUTUBE_HANDLE=@handle)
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


def _get_json(url: str, params: dict[str, Any] | None = None) -> Any:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    with httpx.Client(timeout=TIMEOUT, headers=headers, follow_redirects=True) as client:
        resp = client.get(url, params=params or {})
        resp.raise_for_status()
        return resp.json()


# ----------------------------- pure parsers ------------------------------------
def parse_github_stars(payload: dict[str, Any]) -> int:
    return int(payload.get("stargazers_count", 0))


def parse_reddit_followers(payload: dict[str, Any]) -> int:
    # A user's profile subreddit (u_<name>) carries their follower count.
    sub = payload.get("data", {}).get("subreddit") or {}
    return int(sub.get("subscribers", 0) or 0)


def parse_youtube_subscribers(payload: dict[str, Any]) -> int:
    items = payload.get("items") or []
    if not items:
        return 0
    return int(items[0].get("statistics", {}).get("subscriberCount", 0) or 0)


# ----------------------------- live fetchers -----------------------------------
def fetch_github_stars(repo: str) -> int:
    return parse_github_stars(_get_json(f"https://api.github.com/repos/{repo}"))


def _reddit_token(client_id: str, client_secret: str) -> str:
    """App-only OAuth token (client_credentials). Free, no user login."""
    headers = {"User-Agent": USER_AGENT}
    with httpx.Client(timeout=TIMEOUT, headers=headers) as client:
        resp = client.post(
            "https://www.reddit.com/api/v1/access_token",
            auth=(client_id, client_secret),
            data={"grant_type": "client_credentials"},
        )
        resp.raise_for_status()
        return resp.json()["access_token"]


def fetch_reddit_followers(username: str, client_id: str, client_secret: str) -> int:
    token = _reddit_token(client_id, client_secret)
    headers = {"User-Agent": USER_AGENT, "Authorization": f"bearer {token}"}
    with httpx.Client(timeout=TIMEOUT, headers=headers, follow_redirects=True) as client:
        resp = client.get(f"https://oauth.reddit.com/user/{username}/about")
        resp.raise_for_status()
        return parse_reddit_followers(resp.json())


def fetch_youtube_subscribers(api_key: str, channel_id: str = "", handle: str = "") -> int:
    params: dict[str, Any] = {"part": "statistics", "key": api_key}
    if channel_id:
        params["id"] = channel_id
    elif handle:
        params["forHandle"] = handle.lstrip("@")
    else:
        raise ValueError("YouTube needs a channel id or handle")
    return parse_youtube_subscribers(_get_json("https://www.googleapis.com/youtube/v3/channels", params))


# ----------------------------- orchestration -----------------------------------
def _sources() -> list[tuple[str, str, Any]]:
    """Return (metric_key, label, callable) for every configured free source."""
    out: list[tuple[str, str, Any]] = []

    repo = os.environ.get("HUB_GITHUB_REPO", "").strip()
    if repo:
        out.append(("stars", f"{repo} GitHub stars", lambda: fetch_github_stars(repo)))

    reddit_user = os.environ.get("HUB_REDDIT_USER", "").strip()
    reddit_id = os.environ.get("HUB_REDDIT_CLIENT_ID", "").strip()
    reddit_secret = os.environ.get("HUB_REDDIT_CLIENT_SECRET", "").strip()
    if reddit_user and reddit_id and reddit_secret:
        out.append(("reddit_followers", f"Reddit u/{reddit_user} followers",
                    lambda: fetch_reddit_followers(reddit_user, reddit_id, reddit_secret)))

    yt_key = os.environ.get("HUB_YOUTUBE_API_KEY", "").strip()
    yt_id = os.environ.get("HUB_YOUTUBE_CHANNEL_ID", "").strip()
    yt_handle = os.environ.get("HUB_YOUTUBE_HANDLE", "").strip()
    if yt_key and (yt_id or yt_handle):
        out.append(("youtube_subscribers", "YouTube subscribers",
                    lambda: fetch_youtube_subscribers(yt_key, yt_id, yt_handle)))

    return out


def run_metrics(db: Session) -> dict[str, Any]:
    result: dict[str, Any] = {}
    if os.environ.get("HUB_SCOUT_OFFLINE") == "1":
        return result
    for key, label, fetch in _sources():
        try:
            value = fetch()
        except Exception as exc:
            log_activity(db, "system", f"Metrics: could not read {label} ({exc})")
            result[key] = None
            continue
        db.add(models.GrowthMetric(metric=key, value=value, source="derived"))
        log_activity(db, "system", f"Metrics: {label} = {value}")
        result[key] = value
    db.commit()
    return result
