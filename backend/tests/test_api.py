"""API + workflow tests via TestClient (real app, isolated temp DB)."""
from __future__ import annotations

from app import models
from app.db import SessionLocal


def _seed(**rows):
    db = SessionLocal()
    try:
        for obj in rows.get("objs", []):
            db.add(obj)
        db.commit()
    finally:
        db.close()


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_home_shape_when_empty(client):
    r = client.get("/api/home")
    assert r.status_code == 200
    body = r.json()
    for key in ("today", "do_next", "best_opportunity", "biggest_proof_gap", "growth", "activity"):
        assert key in body
    today = body["today"]
    assert today["opportunities_found"]["value"] == 0
    assert today["critical_issues"]["tone"] == "green"


def test_approval_workflow_post(client):
    _seed(objs=[models.DraftPost(topic="Demo", body="hello", impact="HIGH")])
    pending = client.get("/api/approvals").json()
    assert len(pending) == 1 and pending[0]["category"] == "post"
    pid = pending[0]["id"]

    # Edit keeps it pending.
    r = client.patch(f"/api/approvals/post/{pid}", json={"body": "edited body"})
    assert r.status_code == 200 and r.json()["body"] == "edited body"
    assert len(client.get("/api/approvals").json()) == 1

    # Approve removes it from the pending queue.
    r = client.post(f"/api/approvals/post/{pid}/approve")
    assert r.status_code == 200 and r.json()["status"] == "approved"
    assert client.get("/api/approvals").json() == []


def test_create_and_reject_task(client):
    r = client.post("/api/approvals/task", json={"title": "Call supplier", "impact": "LOW"})
    assert r.status_code == 200
    tid = r.json()["id"]
    r = client.post(f"/api/approvals/task/{tid}/reject")
    assert r.json()["status"] == "rejected"


def test_do_next_prioritizes_critical_proof_gap(client):
    _seed(objs=[
        models.ProofGap(claim="Critical unproven claim", status="UNPROVEN", severity=5),
        models.DraftPost(topic="p", body="b", impact="HIGH"),
    ])
    nxt = client.get("/api/home").json()["do_next"]
    assert nxt["category"] == "proof_gap"
    assert "Critical unproven claim" in nxt["title"]


def test_proof_gaps_sorted_and_updatable(client):
    _seed(objs=[
        models.ProofGap(claim="low", status="UNPROVEN", severity=1),
        models.ProofGap(claim="high", status="UNPROVEN", severity=5),
    ])
    gaps = client.get("/api/proof-gaps").json()
    assert gaps[0]["claim"] == "high"  # highest severity first
    gid = gaps[0]["id"]
    r = client.patch(f"/api/proof-gaps/{gid}", json={"status": "PROVEN", "evidence": "make ci green"})
    assert r.status_code == 200 and r.json()["status"] == "PROVEN"
    # Now it drops out of the open-gap homepage count.
    assert client.get("/api/home").json()["today"]["proof_gaps"]["value"] == 1


def test_opportunity_actions(client):
    _seed(objs=[models.Opportunity(title="provenance trust evidence", source="GitHub",
                                   url="https://gh.test/1", reason="r", score=88, external_id="1")])
    opps = client.get("/api/opportunities").json()
    assert len(opps) == 1
    oid = opps[0]["id"]
    r = client.post(f"/api/opportunities/{oid}/save")
    assert r.json()["status"] == "saved"
    assert client.get("/api/opportunities?status=new").json() == []


def test_growth_manual_metric(client):
    r = client.put("/api/growth/followers", json={"value": 42})
    assert r.status_code == 200
    cards = client.get("/api/growth").json()["cards"]
    followers = next(c for c in cards if c["metric"] == "followers")
    assert followers["value"] == 42 and followers["source"] == "manual"
    artifacts = next(c for c in cards if c["metric"] == "artifacts")
    assert artifacts["source"] == "derived"


def test_agents_run_endpoint_creates_proof_gaps(client):
    # ProofGap seeds base claims even with no network; assert the endpoint is real.
    r = client.post("/api/agents/run")
    assert r.status_code == 200
    assert r.json()["proof_gaps_created"] >= 1
