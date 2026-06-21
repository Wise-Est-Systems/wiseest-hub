"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";
import { Badge, Button, Card } from "@/components/ui";
import type { GrowthCard } from "@/lib/types";

const LABELS: Record<string, string> = {
  users: "Users",
  followers: "Followers",
  downloads: "Downloads",
  mentions: "Mentions",
  artifacts: "Artifacts Created",
  opportunities: "Opportunities",
  stars: "GitHub Stars",
  reddit_followers: "Reddit Followers",
  youtube_subscribers: "YouTube Subscribers",
};

export default function GrowthPage() {
  const { data, error, loading, reload } = useData<{ cards: GrowthCard[] }>("/api/growth");
  const [editing, setEditing] = useState<string | null>(null);
  const [value, setValue] = useState("");
  const [busy, setBusy] = useState(false);

  async function save(metric: string) {
    setBusy(true);
    try {
      await api.put(`/api/growth/${metric}`, { value: Number(value) || 0 });
      setEditing(null);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  if (error) return <Card className="text-red-300">Can&apos;t reach the hub: {error}</Card>;
  if (loading || !data) return <p className="text-zinc-500">Loading…</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Growth</h1>
      <p className="text-sm text-zinc-500">
        Derived numbers are counted from real hub activity. Manual numbers you enter from your own
        dashboards — nothing here is invented.
      </p>
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {data.cards.map((c) => (
          <Card key={c.metric} className="space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-sm text-zinc-400">{LABELS[c.metric] ?? c.metric}</span>
              <Badge tone="neutral">{c.source}</Badge>
            </div>
            <div className="flex items-end gap-3">
              <span className="text-4xl font-bold tabular-nums">{c.value}</span>
              {c.weekly_growth !== 0 && (
                <span className={c.weekly_growth > 0 ? "text-emerald-400" : "text-red-400"}>
                  {c.weekly_growth > 0 ? "+" : ""}
                  {c.weekly_growth} / wk
                </span>
              )}
            </div>
            {c.source === "manual" &&
              (editing === c.metric ? (
                <div className="flex gap-2">
                  <input
                    type="number"
                    className="w-32 rounded-lg border border-line bg-bg px-3 py-2 text-sm"
                    value={value}
                    onChange={(e) => setValue(e.target.value)}
                  />
                  <Button onClick={() => save(c.metric)} disabled={busy}>Save</Button>
                  <Button variant="ghost" onClick={() => setEditing(null)}>Cancel</Button>
                </div>
              ) : (
                <Button
                  variant="ghost"
                  onClick={() => {
                    setEditing(c.metric);
                    setValue(String(c.value));
                  }}
                >
                  Update
                </Button>
              ))}
          </Card>
        ))}
      </div>
    </div>
  );
}
