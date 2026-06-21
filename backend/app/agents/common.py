"""Shared agent helpers: keywords, scoring, activity logging."""
from __future__ import annotations

from sqlalchemy.orm import Session

from app import models

# The signals III cares about. Used by Scout (search) and ProofGap (claim mining).
KEYWORDS = [
    "verification",
    "provenance",
    "deepfake",
    "authenticity",
    "AI governance",
    "trust",
    "evidence",
    "proof",
]


def log_activity(db: Session, kind: str, message: str) -> models.Activity:
    """Append one row to the activity feed and flush so callers can read the id."""
    a = models.Activity(kind=kind, message=message)
    db.add(a)
    db.flush()
    return a


def score_text(text: str) -> int:
    """Real, deterministic opportunity score in 0-100.

    More distinct target keywords present -> higher score. No randomness, no faking:
    the number is a transparent function of the matched signal words.
    """
    if not text:
        return 0
    low = text.lower()
    hits = sorted({kw for kw in KEYWORDS if kw.lower() in low})
    if not hits:
        return 0
    # Base 40 for any hit, +12 per additional distinct keyword, capped at 100.
    return min(100, 40 + (len(hits) - 1) * 12 + len(hits) * 3)


def suggested_action_for(score: int) -> str:
    if score >= 70:
        return "Reply"
    if score >= 45:
        return "Engage"
    return "Watch"
