"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";
import { Badge, Button, Card } from "@/components/ui";
import type { Opportunity } from "@/lib/types";

export default function OpportunitiesPage() {
  const { data, error, loading, reload } = useData<Opportunity[]>("/api/opportunities");
  const [busy, setBusy] = useState(false);

  async function act(o: Opportunity, action: "reply" | "save" | "ignore") {
    setBusy(true);
    try {
      await api.post(`/api/opportunities/${o.id}/${action}`);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  if (error) return <Card className="text-red-300">Can&apos;t reach the hub: {error}</Card>;
  if (loading || !data) return <p className="text-zinc-500">Loading…</p>;

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Opportunities</h1>
      {data.length === 0 && <Card className="text-zinc-500">No opportunities yet. Refresh the board to scan.</Card>}
      <div className="space-y-3">
        {data.map((o) => (
          <Card key={o.id} className="space-y-3">
            <div className="flex items-start justify-between gap-3">
              <a href={o.url} target="_blank" rel="noreferrer" className="font-semibold hover:underline">
                {o.title}
              </a>
              <Badge>{o.status === "new" ? `Score ${o.score}` : o.status}</Badge>
            </div>
            <div className="flex flex-wrap items-center gap-2 text-sm text-zinc-400">
              <Badge>{o.source}</Badge>
              <span>{o.reason}</span>
            </div>
            <div className="flex flex-wrap gap-2">
              <Button onClick={() => act(o, "reply")} disabled={busy}>Reply</Button>
              <Button variant="ghost" onClick={() => act(o, "save")} disabled={busy}>Save</Button>
              <Button variant="ghost" onClick={() => act(o, "ignore")} disabled={busy}>Ignore</Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
