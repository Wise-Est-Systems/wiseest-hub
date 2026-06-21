"""Read-side logic shared by the homepage and approval routers. Pure functions
of the DB so the API stays thin and the frontend stays dumb."""
from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import models, serialize
from app.agents.proofgap import open_gap_counts

IMPACT_RANK = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
DERIVED_METRICS = ("artifacts", "opportunities", "stars", "reddit_followers", "youtube_subscribers")


def _count(db: Session, model, *conds) -> int:
    stmt = select(func.count()).select_from(model)
    for c in conds:
        stmt = stmt.where(c)
    return int(db.scalar(stmt) or 0)


def today_counts(db: Session) -> dict[str, Any]:
    opps = _count(db, models.Opportunity, models.Opportunity.status == "new")
    posts_waiting = _count(db, models.DraftPost, models.DraftPost.status == "pending") + _count(
        db, models.DraftOutreach, models.DraftOutreach.status == "pending"
    )
    gaps = open_gap_counts(db)

    def card(value: int, *, good_when_high: bool = False, attention: bool = False, urgent: bool = False) -> dict:
        if urgent and value > 0:
            tone = "red"
        elif attention and value > 0:
            tone = "yellow"
        elif good_when_high and value > 0:
            tone = "green"
        else:
            tone = "green" if value == 0 else "neutral"
        return {"value": value, "tone": tone}

    return {
        "opportunities_found": card(opps, good_when_high=True),
        "posts_waiting": card(posts_waiting, attention=True),
        "proof_gaps": card(gaps["open"], attention=True),
        "critical_issues": card(gaps["critical"], urgent=True),
    }


def list_pending_approvals(db: Session) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for p in db.scalars(select(models.DraftPost).where(models.DraftPost.status == "pending")).all():
        items.append(serialize.draft_post(p))
    for o in db.scalars(select(models.DraftOutreach).where(models.DraftOutreach.status == "pending")).all():
        items.append(serialize.draft_outreach(o))
    for t in db.scalars(select(models.Approval).where(models.Approval.status == "pending")).all():
        items.append(serialize.approval_task(t))
    items.sort(key=lambda i: (-IMPACT_RANK.get(i.get("impact", "MEDIUM"), 2), i.get("created_at") or ""))
    return items


def best_opportunity(db: Session) -> dict[str, Any] | None:
    o = db.scalars(
        select(models.Opportunity)
        .where(models.Opportunity.status == "new")
        .order_by(models.Opportunity.score.desc(), models.Opportunity.created_at.desc())
        .limit(1)
    ).first()
    return serialize.opportunity(o) if o else None


def biggest_proof_gap(db: Session) -> dict[str, Any] | None:
    p = db.scalars(
        select(models.ProofGap)
        .where(models.ProofGap.status != "PROVEN")
        .order_by(models.ProofGap.severity.desc(), models.ProofGap.created_at.asc())
        .limit(1)
    ).first()
    return serialize.proof_gap(p) if p else None


def do_next(db: Session) -> dict[str, Any] | None:
    """Exactly one action: the single highest-priority thing to do right now."""
    # 1) A critical, unproven claim outranks everything.
    gap = db.scalars(
        select(models.ProofGap)
        .where(models.ProofGap.status == "UNPROVEN", models.ProofGap.severity >= 4)
        .order_by(models.ProofGap.severity.desc(), models.ProofGap.created_at.asc())
        .limit(1)
    ).first()
    if gap:
        return {
            "title": f"Validate claim: {gap.claim}",
            "impact": "HIGH",
            "category": "proof_gap",
            "action_label": "View",
            "target_id": gap.id,
        }
    # 2) Highest-impact pending approval.
    pending = list_pending_approvals(db)
    if pending:
        top = pending[0]
        return {
            "title": f"Approve {top['category']}: {top['title']}",
            "impact": top.get("impact", "MEDIUM"),
            "category": top["category"],
            "action_label": "Approve",
            "target_id": top["id"],
        }
    # 3) Otherwise engage the best opportunity.
    opp = best_opportunity(db)
    if opp:
        return {
            "title": f"{opp['suggested_action']}: {opp['title']}",
            "impact": "MEDIUM",
            "category": "opportunity",
            "action_label": "View",
            "target_id": opp["id"],
        }
    return None


def _latest_metric(db: Session, metric: str) -> int:
    row = db.scalars(
        select(models.GrowthMetric)
        .where(models.GrowthMetric.metric == metric)
        .order_by(models.GrowthMetric.captured_at.desc())
        .limit(1)
    ).first()
    return int(row.value) if row else 0


def growth_summary(db: Session) -> dict[str, Any]:
    """Manual metrics come from what the operator entered; derived metrics are real
    internal counts. Nothing here is invented."""
    artifacts = (
        _count(db, models.DraftPost)
        + _count(db, models.DraftOutreach)
        + _count(db, models.Opportunity)
    )
    opportunities = _count(db, models.Opportunity)
    return {
        "users": _latest_metric(db, "users"),
        "followers": _latest_metric(db, "followers"),
        "downloads": _latest_metric(db, "downloads"),
        "mentions": _latest_metric(db, "mentions"),
        "artifacts": artifacts,
        "opportunities": opportunities,
        "stars": _latest_metric(db, "stars"),
        "reddit_followers": _latest_metric(db, "reddit_followers"),
        "youtube_subscribers": _latest_metric(db, "youtube_subscribers"),
    }
