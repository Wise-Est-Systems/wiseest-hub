"""Agent logic: parsing, scoring, dedup, and the generators. No network here —
the live fetchers are exercised separately; these lock the deterministic logic."""
from __future__ import annotations

from app import models
from app.agents import content, metrics, outreach, proofgap, scout
from app.agents.common import score_text


def test_score_text_rewards_more_signals():
    assert score_text("a post about cooking") == 0
    one = score_text("a note on provenance")
    two = score_text("provenance and verification together")
    assert 0 < one < two <= 100


def test_from_hackernews_parses_real_shape():
    payload = {"hits": [
        {"objectID": "111", "title": "Provenance for AI", "url": "https://x.test/1"},
        {"objectID": "222", "story_title": "Verification debate", "url": None},
        {"objectID": "333"},  # no title -> dropped
    ]}
    rows = scout.from_hackernews(payload)
    assert len(rows) == 2
    assert rows[0]["source"] == "HackerNews"
    assert rows[0]["external_id"] == "111"
    assert rows[1]["url"].startswith("https://news.ycombinator.com/item?id=222")


def test_from_github_and_reddit_parse():
    gh = scout.from_github({"items": [{"id": 9, "title": "deepfake authenticity", "html_url": "https://gh.test/9"}]})
    assert gh[0]["source"] == "GitHub" and gh[0]["external_id"] == "9"
    rd = scout.from_reddit({"data": {"children": [
        {"data": {"id": "abc", "title": "trust and evidence", "permalink": "/r/x/abc"}}
    ]}})
    assert rd[0]["source"] == "Reddit"
    assert rd[0]["url"] == "https://www.reddit.com/r/x/abc"


def test_store_opportunities_dedups(db):
    rows = scout.from_hackernews({"hits": [
        {"objectID": "1", "title": "provenance verification", "url": "https://x.test/1"},
        {"objectID": "1", "title": "provenance verification", "url": "https://x.test/1"},
    ]})
    created = scout.store_opportunities(db, rows)
    db.commit()
    assert created == 1
    # Re-storing the same external id creates nothing new.
    again = scout.store_opportunities(db, rows)
    db.commit()
    assert again == 0
    assert db.query(models.Opportunity).count() == 1


def test_content_drafts_from_proven_claim(db):
    db.add(models.ProofGap(claim="Desktop verification works", status="PROVEN", evidence="ran the gate"))
    db.commit()
    out = content.run_content(db)
    assert out["created"] >= 1
    posts = db.query(models.DraftPost).all()
    assert any("PROVEN" in p.body for p in posts)
    assert all(p.status == "pending" for p in posts)  # never auto-published
    # Idempotent: second run makes no duplicate.
    assert content.run_content(db)["created"] == 0


def test_outreach_only_for_high_score(db):
    db.add(models.Opportunity(title="provenance verification trust", source="GitHub",
                              url="https://gh.test/1", reason="r", score=85, external_id="1"))
    db.add(models.Opportunity(title="weak topic", source="GitHub",
                              url="https://gh.test/2", reason="r", score=20, external_id="2"))
    db.commit()
    out = outreach.run_outreach(db)
    assert out["created"] == 1
    drafts = db.query(models.DraftOutreach).all()
    assert len(drafts) == 1 and drafts[0].status == "pending"


def test_proofgap_seeds_base_claims_and_mines(db):
    db.add(models.DraftPost(topic="t", body="Our system is fully secure and tamper-proof.", impact="HIGH"))
    db.commit()
    out = proofgap.run_proofgap(db)
    claims = [g.claim.lower() for g in db.query(models.ProofGap).all()]
    assert out["created"] >= len(proofgap.BASE_CLAIMS)
    assert any("desktop verification" in c for c in claims)
    assert any("secure" in c for c in claims)  # mined from the draft
    # All open claims default UNPROVEN.
    assert all(g.status == "UNPROVEN" for g in db.query(models.ProofGap).all())


def test_metrics_noops_when_offline(db):
    # conftest sets HUB_SCOUT_OFFLINE=1, so no network and no snapshot is written.
    out = metrics.run_metrics(db)
    assert out == {}
    assert db.query(models.GrowthMetric).count() == 0


def test_metric_parsers_read_real_shapes():
    assert metrics.parse_github_stars({"stargazers_count": 7}) == 7
    assert metrics.parse_reddit_followers({"data": {"subreddit": {"subscribers": 12}}}) == 12
    assert metrics.parse_reddit_followers({"data": {}}) == 0
    yt = {"items": [{"statistics": {"subscriberCount": "340"}}]}
    assert metrics.parse_youtube_subscribers(yt) == 340
    assert metrics.parse_youtube_subscribers({"items": []}) == 0


def test_mine_claims_ignores_plain_text():
    assert proofgap.mine_claims("Just a friendly hello to everyone.") == []
    mined = proofgap.mine_claims("This is verified and reproducible.")
    assert mined and mined[0][1] >= 4
