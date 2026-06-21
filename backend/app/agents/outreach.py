"""OUTREACH — drafts personalized messages from high-scoring opportunities.
Enters the queue, never auto-sends. Deterministic generator."""
from __future__ import annotations

from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.agents.common import log_activity

OUTREACH_SCORE_THRESHOLD = 70


def _opps_with_pending_outreach(db: Session) -> set[int]:
    rows = db.scalars(
        select(models.DraftOutreach.opportunity_id).where(
            models.DraftOutreach.status == "pending"
        )
    ).all()
    return {r for r in rows if r is not None}


def compose_message(opp: models.Opportunity) -> dict[str, str]:
    recipient = f"author of the {opp.source} thread"
    body = (
        f"Hi — saw your {opp.source} discussion: \"{opp.title[:120]}\".\n\n"
        f"I work on verifiable provenance for AI-assisted work — making each claim "
        f"carry its own checkable evidence. Given the thread, thought it was directly "
        f"relevant. Happy to share a working demo and the receipts behind it.\n\n"
        f"Reference: {opp.url}"
    )
    return {"recipient": recipient, "body": body}


def run_outreach(db: Session) -> dict[str, Any]:
    have = _opps_with_pending_outreach(db)
    opps = db.scalars(
        select(models.Opportunity)
        .where(
            models.Opportunity.status == "new",
            models.Opportunity.score >= OUTREACH_SCORE_THRESHOLD,
        )
        .order_by(models.Opportunity.score.desc())
        .limit(5)
    ).all()
    created = 0
    for opp in opps:
        if opp.id in have:
            continue
        msg = compose_message(opp)
        db.add(
            models.DraftOutreach(
                opportunity_id=opp.id,
                recipient=msg["recipient"],
                body=msg["body"],
                impact="HIGH",
            )
        )
        have.add(opp.id)
        created += 1
    if created:
        log_activity(db, "outreach", f"Outreach drafted {created} message(s) for your review")
    db.commit()
    return {"created": created}
