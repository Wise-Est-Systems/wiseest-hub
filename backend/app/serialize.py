"""Turn ORM rows into plain JSON-able dicts. One place, no surprises."""
from __future__ import annotations

from typing import Any

from app import models


def _iso(dt) -> str | None:
    return dt.isoformat() if dt else None


def activity(a: models.Activity) -> dict[str, Any]:
    return {"id": a.id, "kind": a.kind, "message": a.message, "created_at": _iso(a.created_at)}


def opportunity(o: models.Opportunity) -> dict[str, Any]:
    return {
        "id": o.id,
        "title": o.title,
        "source": o.source,
        "url": o.url,
        "reason": o.reason,
        "score": o.score,
        "suggested_action": o.suggested_action,
        "status": o.status,
        "created_at": _iso(o.created_at),
    }


def proof_gap(p: models.ProofGap) -> dict[str, Any]:
    return {
        "id": p.id,
        "claim": p.claim,
        "status": p.status,
        "evidence": p.evidence,
        "severity": p.severity,
        "recommended_action": p.recommended_action,
        "created_at": _iso(p.created_at),
        "updated_at": _iso(p.updated_at),
    }


def draft_post(d: models.DraftPost) -> dict[str, Any]:
    return {
        "id": d.id,
        "category": "post",
        "title": d.topic,
        "body": d.body,
        "impact": d.impact,
        "status": d.status,
        "created_at": _iso(d.created_at),
        "decided_at": _iso(d.decided_at),
    }


def draft_outreach(d: models.DraftOutreach) -> dict[str, Any]:
    return {
        "id": d.id,
        "category": "outreach",
        "title": f"Reach out to {d.recipient}",
        "recipient": d.recipient,
        "opportunity_id": d.opportunity_id,
        "body": d.body,
        "impact": d.impact,
        "status": d.status,
        "created_at": _iso(d.created_at),
        "decided_at": _iso(d.decided_at),
    }


def approval_task(a: models.Approval) -> dict[str, Any]:
    return {
        "id": a.id,
        "category": "task",
        "title": a.title,
        "body": a.body,
        "impact": a.impact,
        "status": a.status,
        "created_at": _iso(a.created_at),
        "decided_at": _iso(a.decided_at),
    }
