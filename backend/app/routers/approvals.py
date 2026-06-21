"""Approval Center — Posts, Outreach, Tasks. Approve / Edit / Reject. Nothing more."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, serialize, services
from app.agents.common import log_activity
from app.db import get_session, now_utc

router = APIRouter(prefix="/api/approvals", tags=["approvals"])

# category -> (model, serializer, title_field, has_body)
_CATS = {
    "post": (models.DraftPost, serialize.draft_post, "topic"),
    "outreach": (models.DraftOutreach, serialize.draft_outreach, "recipient"),
    "task": (models.Approval, serialize.approval_task, "title"),
}


def _resolve(category: str, item_id: int, db: Session):
    if category not in _CATS:
        raise HTTPException(400, f"category must be one of {list(_CATS)}")
    model, ser, title_field = _CATS[category]
    obj = db.get(model, item_id)
    if not obj:
        raise HTTPException(404, f"{category} {item_id} not found")
    return obj, ser, title_field


@router.get("")
def list_approvals(db: Session = Depends(get_session)):
    """Pending items across all three categories, highest-impact first."""
    return services.list_pending_approvals(db)


@router.post("/task")
def create_task(payload: dict[str, Any] = Body(...), db: Session = Depends(get_session)):
    title = (payload.get("title") or "").strip()
    if not title:
        raise HTTPException(400, "title is required")
    task = models.Approval(
        title=title,
        body=(payload.get("body") or "").strip(),
        impact=(payload.get("impact") or "MEDIUM").upper(),
    )
    db.add(task)
    log_activity(db, "system", f"Task added to queue: {title[:80]}")
    db.commit()
    return serialize.approval_task(task)


@router.post("/{category}/{item_id}/approve")
def approve(category: str, item_id: int, db: Session = Depends(get_session)):
    obj, ser, title_field = _resolve(category, item_id, db)
    obj.status = "approved"
    obj.decided_at = now_utc()
    log_activity(db, "approval", f"{category.capitalize()} approved: {getattr(obj, title_field)[:80]}")
    db.commit()
    return ser(obj)


@router.post("/{category}/{item_id}/reject")
def reject(category: str, item_id: int, db: Session = Depends(get_session)):
    obj, ser, title_field = _resolve(category, item_id, db)
    obj.status = "rejected"
    obj.decided_at = now_utc()
    log_activity(db, "approval", f"{category.capitalize()} rejected: {getattr(obj, title_field)[:80]}")
    db.commit()
    return ser(obj)


@router.patch("/{category}/{item_id}")
def edit(category: str, item_id: int, payload: dict[str, Any] = Body(...), db: Session = Depends(get_session)):
    obj, ser, title_field = _resolve(category, item_id, db)
    if "title" in payload and payload["title"] is not None:
        setattr(obj, title_field, str(payload["title"]).strip())
    if "body" in payload and payload["body"] is not None and hasattr(obj, "body"):
        obj.body = str(payload["body"]).strip()
    if "impact" in payload and payload["impact"]:
        obj.impact = str(payload["impact"]).upper()
    log_activity(db, "approval", f"{category.capitalize()} edited: {getattr(obj, title_field)[:80]}")
    db.commit()
    return ser(obj)
