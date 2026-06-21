"""Opportunities page + Reply/Save/Ignore actions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, serialize
from app.agents.common import log_activity
from app.db import get_session

router = APIRouter(prefix="/api/opportunities", tags=["opportunities"])

_ACTIONS = {"reply": "replied", "save": "saved", "ignore": "ignored"}


@router.get("")
def list_opportunities(status: str | None = None, db: Session = Depends(get_session)):
    stmt = select(models.Opportunity)
    if status:
        stmt = stmt.where(models.Opportunity.status == status)
    stmt = stmt.order_by(models.Opportunity.score.desc(), models.Opportunity.created_at.desc())
    return [serialize.opportunity(o) for o in db.scalars(stmt).all()]


@router.post("/{opp_id}/{action}")
def act_on_opportunity(opp_id: int, action: str, db: Session = Depends(get_session)):
    if action not in _ACTIONS:
        raise HTTPException(400, f"action must be one of {list(_ACTIONS)}")
    opp = db.get(models.Opportunity, opp_id)
    if not opp:
        raise HTTPException(404, "opportunity not found")
    opp.status = _ACTIONS[action]
    log_activity(db, "opportunity", f"Opportunity {action}: {opp.title[:80]}")
    db.commit()
    return serialize.opportunity(opp)
