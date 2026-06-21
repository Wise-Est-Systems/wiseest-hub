"""CONTENT — drafts posts from REAL internal events. Always enters the queue,
never auto-publishes. Deterministic generator: same inputs -> same draft."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.agents.common import log_activity


def _pending_topics(db: Session) -> set[str]:
    rows = db.scalars(
        select(models.DraftPost.topic).where(models.DraftPost.status == "pending")
    ).all()
    return {t.strip().lower() for t in rows}


def _compose(topic: str, body: str, impact: str) -> dict[str, str]:
    return {"topic": topic, "body": body, "impact": impact}


def build_drafts(db: Session) -> list[dict[str, str]]:
    """Decide what is worth posting about right now, from real rows only."""
    drafts: list[dict[str, str]] = []

    # 1) A claim just moved to PROVEN -> a receipt worth sharing.
    proven = db.scalars(
        select(models.ProofGap)
        .where(models.ProofGap.status == "PROVEN")
        .order_by(models.ProofGap.updated_at.desc())
        .limit(1)
    ).first()
    if proven:
        topic = f"Proof: {proven.claim}"
        body = (
            f"Receipt update — the claim \"{proven.claim}\" is now PROVEN.\n\n"
            f"Evidence: {proven.evidence or 'recorded in the hub'}.\n\n"
            f"We post proof, not promises."
        )
        drafts.append(_compose(topic, body, "HIGH"))

    # 2) A strong, fresh opportunity topic -> a build-in-public post.
    opp = db.scalars(
        select(models.Opportunity)
        .where(models.Opportunity.status == "new", models.Opportunity.score >= 70)
        .order_by(models.Opportunity.score.desc(), models.Opportunity.created_at.desc())
        .limit(1)
    ).first()
    if opp:
        topic = f"On the {opp.source} discussion: {opp.title[:80]}"
        body = (
            f"Seeing active discussion about {opp.title[:120]} on {opp.source}.\n\n"
            f"Here is where verifiable provenance changes the outcome — and how we "
            f"make every claim carry its own evidence."
        )
        drafts.append(_compose(topic, body, "MEDIUM"))

    return drafts


def run_content(db: Session) -> dict[str, Any]:
    existing = _pending_topics(db)
    created = 0
    for d in build_drafts(db):
        if d["topic"].strip().lower() in existing:
            continue
        existing.add(d["topic"].strip().lower())
        db.add(models.DraftPost(topic=d["topic"], body=d["body"], impact=d["impact"]))
        created += 1
    if created:
        log_activity(db, "content", f"Content drafted {created} post(s) for your review")
    db.commit()
    return {"created": created}
