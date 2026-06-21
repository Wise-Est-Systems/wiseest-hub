"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";
import { Badge, Button, Card, SectionTitle } from "@/components/ui";
import type { Approval } from "@/lib/types";

export default function ApprovalsPage() {
  const { data, error, loading, reload } = useData<Approval[]>("/api/approvals");
  const [editing, setEditing] = useState<number | null>(null);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);

  async function act(item: Approval, action: "approve" | "reject") {
    setBusy(true);
    try {
      await api.post(`/api/approvals/${item.category}/${item.id}/${action}`);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  async function saveEdit(item: Approval) {
    setBusy(true);
    try {
      await api.patch(`/api/approvals/${item.category}/${item.id}`, { body: draft });
      setEditing(null);
      await reload();
    } finally {
      setBusy(false);
    }
  }

  if (error) return <Card className="text-red-300">Can&apos;t reach the hub: {error}</Card>;
  if (loading || !data) return <p className="text-zinc-500">Loading…</p>;

  const groups: Approval["category"][] = ["post", "outreach", "task"];
  const labels: Record<string, string> = { post: "Posts", outreach: "Outreach", task: "Tasks" };

  return (
    <div className="space-y-8">
      <h1 className="text-2xl font-bold">Approval Center</h1>
      {data.length === 0 && <Card className="text-emerald-400">Queue is clear. Nothing waiting.</Card>}

      {groups.map((g) => {
        const items = data.filter((i) => i.category === g);
        if (items.length === 0) return null;
        return (
          <section key={g}>
            <SectionTitle>{labels[g]}</SectionTitle>
            <div className="space-y-3">
              {items.map((item) => (
                <Card key={`${item.category}-${item.id}`} className="space-y-3">
                  <div className="flex items-start justify-between gap-3">
                    <p className="font-semibold">{item.title}</p>
                    <Badge>{item.impact}</Badge>
                  </div>
                  {editing === item.id ? (
                    <textarea
                      className="w-full rounded-xl border border-line bg-bg p-3 text-sm text-zinc-200"
                      rows={5}
                      value={draft}
                      onChange={(e) => setDraft(e.target.value)}
                    />
                  ) : (
                    item.body && <p className="whitespace-pre-wrap text-sm text-zinc-400">{item.body}</p>
                  )}
                  <div className="flex flex-wrap gap-2">
                    {editing === item.id ? (
                      <>
                        <Button onClick={() => saveEdit(item)} disabled={busy}>Save</Button>
                        <Button variant="ghost" onClick={() => setEditing(null)}>Cancel</Button>
                      </>
                    ) : (
                      <>
                        <Button onClick={() => act(item, "approve")} disabled={busy}>Approve</Button>
                        <Button
                          variant="ghost"
                          onClick={() => {
                            setEditing(item.id);
                            setDraft(item.body ?? "");
                          }}
                        >
                          Edit
                        </Button>
                        <Button variant="danger" onClick={() => act(item, "reject")} disabled={busy}>
                          Reject
                        </Button>
                      </>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}
