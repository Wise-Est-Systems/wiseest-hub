"""Manual refresh. Operator never configures agents — but a single 'refresh now'
button is honest and useful. Returns plain counts, no runtime detail."""
from __future__ import annotations

from fastapi import APIRouter

from app.agents.runner import run_all

router = APIRouter(prefix="/api/agents", tags=["agents"])


@router.post("/run")
def run_agents_now():
    result = run_all()
    return {
        "ok": True,
        "opportunities_created": result.get("scout", {}).get("created", 0),
        "posts_created": result.get("content", {}).get("created", 0),
        "outreach_created": result.get("outreach", {}).get("created", 0),
        "proof_gaps_created": result.get("proofgap", {}).get("created", 0),
    }
