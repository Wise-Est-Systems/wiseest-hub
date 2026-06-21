"use client";

import { useState } from "react";
import Link from "next/link";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";
import { Badge, Button, Card, SectionTitle, toneClass } from "@/components/ui";
import type { Home, Stat } from "@/lib/types";

const STAT_LABELS: Record<string, string> = {
  opportunities_found: "Opportunities Found",
  posts_waiting: "Posts Waiting",
  proof_gaps: "Proof Gaps",
  critical_issues: "Critical Issues",
};

function StatCard({ label, stat }: { label: string; stat: Stat }) {
  return (
    <Card className="flex flex-col gap-1">
      <span className="text-sm text-zinc-400">{label}</span>
      <span className={`text-4xl font-bold tabular-nums ${toneClass(stat.tone)}`}>{stat.value}</span>
    </Card>
  );
}

export default function BoardPage() {
  const { data, error, loading, reload } = useData<Home>("/api/home");
  const [busy, setBusy] = useState(false);

  async function refreshAgents() {
    setBusy(true);
    try {
      await api.post("/api/agents/run");
      await reload();
    } finally {
      setBusy(false);
    }
  }

  async function approveDoNext() {
    if (!data?.do_next) return;
    setBusy(true);
    try {
      await api.post(`/api/approvals/${data.do_next.category}/${data.do_next.target_id}/approve`);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  if (error) {
    return (
      <Card className="text-center">
        <p className="text-lg font-semibold text-red-300">Can&apos;t reach the hub</p>
        <p className="mt-1 text-sm text-zinc-400">{error}</p>
        <div className="mt-4">
          <Button onClick={reload}>Try again</Button>
        </div>
      </Card>
    );
  }

  if (loading || !data) {
    return <p className="text-zinc-500">Loading the board…</p>;
  }

  const today = data.today;
  const doNext = data.do_next;
  const opp = data.best_opportunity;
  const gap = data.biggest_proof_gap;

  return (
    <div className="space-y-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Today&apos;s Board</h1>
        <Button variant="ghost" onClick={refreshAgents} disabled={busy}>
          {busy ? "Working…" : "Refresh"}
        </Button>
      </div>

      {/* SECTION 1 — TODAY */}
      <section>
        <SectionTitle>Today</SectionTitle>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {(Object.keys(STAT_LABELS) as (keyof typeof STAT_LABELS)[]).map((k) => (
            <StatCard key={k} label={STAT_LABELS[k]} stat={today[k as keyof typeof today]} />
          ))}
        </div>
      </section>

      {/* SECTION 2 — DO NEXT */}
      <section>
        <SectionTitle>Do Next</SectionTitle>
        <Card className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          {doNext ? (
            <>
              <div className="space-y-2">
                <p className="text-xl font-semibold">{doNext.title}</p>
                <p className="text-sm text-zinc-400">
                  Impact: <Badge>{doNext.impact}</Badge>
                </p>
              </div>
              {doNext.action_label === "Approve" ? (
                <Button onClick={approveDoNext} disabled={busy}>Approve</Button>
              ) : (
                <Link href={doNext.category === "proof_gap" ? "/proof-gaps" : "/opportunities"}>
                  <Button>View</Button>
                </Link>
              )}
            </>
          ) : (
            <p className="text-lg text-emerald-400">All clear. Nothing needs you right now.</p>
          )}
        </Card>
      </section>

      <div className="grid gap-4 sm:grid-cols-2">
        {/* SECTION 3 — BEST OPPORTUNITY */}
        <section>
          <SectionTitle>Best Opportunity</SectionTitle>
          <Card className="flex h-full flex-col gap-3">
            {opp ? (
              <>
                <p className="text-lg font-semibold leading-snug">{opp.title}</p>
                <div className="flex flex-wrap items-center gap-2 text-sm text-zinc-400">
                  <Badge>{opp.source}</Badge>
                  <span>Score {opp.score}</span>
                </div>
                <p className="text-sm text-zinc-400">{opp.reason}</p>
                <div className="mt-auto pt-2">
                  <Link href="/opportunities"><Button variant="ghost">View</Button></Link>
                </div>
              </>
            ) : (
              <p className="text-zinc-500">No opportunities yet. Hit Refresh to scan.</p>
            )}
          </Card>
        </section>

        {/* SECTION 4 — BIGGEST PROOF GAP */}
        <section>
          <SectionTitle>Biggest Proof Gap</SectionTitle>
          <Card className="flex h-full flex-col gap-3">
            {gap ? (
              <>
                <p className="text-lg font-semibold leading-snug">{gap.claim}</p>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge>{gap.status}</Badge>
                  <span className="text-sm text-zinc-400">Severity {gap.severity}/5</span>
                </div>
                <p className="text-sm text-zinc-400">{gap.recommended_action}</p>
                <div className="mt-auto pt-2">
                  <Link href="/proof-gaps"><Button variant="ghost">View</Button></Link>
                </div>
              </>
            ) : (
              <p className="text-emerald-400">No open proof gaps.</p>
            )}
          </Card>
        </section>
      </div>

      {/* SECTION 5 — GROWTH */}
      <section>
        <SectionTitle>Growth</SectionTitle>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ["Users", data.growth.users],
            ["Followers", data.growth.followers],
            ["Downloads", data.growth.downloads],
            ["Artifacts Created", data.growth.artifacts],
          ].map(([label, value]) => (
            <Card key={label as string} className="flex flex-col gap-1">
              <span className="text-sm text-zinc-400">{label}</span>
              <span className="text-3xl font-bold tabular-nums">{value as number}</span>
            </Card>
          ))}
        </div>
      </section>

      {/* SECTION 6 — ACTIVITY */}
      <section>
        <SectionTitle>Activity</SectionTitle>
        <Card className="divide-y divide-line p-0">
          {data.activity.length === 0 ? (
            <p className="p-5 text-zinc-500">No activity yet.</p>
          ) : (
            data.activity.map((a) => (
              <div key={a.id} className="flex items-start justify-between gap-3 px-5 py-3">
                <span className="text-sm text-zinc-200">{a.message}</span>
                <span className="shrink-0 text-xs uppercase tracking-wide text-zinc-600">{a.kind}</span>
              </div>
            ))
          )}
        </Card>
      </section>
    </div>
  );
}
