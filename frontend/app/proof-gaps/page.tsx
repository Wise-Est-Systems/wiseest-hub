"use client";

import { useState } from "react";
import { api } from "@/lib/api";
import { useData } from "@/lib/useData";
import { Badge, Button, Card } from "@/components/ui";
import type { ProofGap } from "@/lib/types";

const STATUSES: ProofGap["status"][] = ["UNPROVEN", "PARTIALLY_PROVEN", "PROVEN"];

export default function ProofGapsPage() {
  const { data, error, loading, reload } = useData<ProofGap[]>("/api/proof-gaps");
  const [editing, setEditing] = useState<number | null>(null);
  const [evidence, setEvidence] = useState("");
  const [status, setStatus] = useState<ProofGap["status"]>("UNPROVEN");
  const [busy, setBusy] = useState(false);

  async function save(g: ProofGap) {
    setBusy(true);
    try {
      await api.patch(`/api/proof-gaps/${g.id}`, { status, evidence });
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
      <h1 className="text-2xl font-bold">Proof Gaps</h1>
      <p className="text-sm text-zinc-500">Claims tracked against evidence. Highest severity first.</p>
      {data.length === 0 && <Card className="text-emerald-400">No claims tracked yet.</Card>}
      <div className="space-y-3">
        {data.map((g) => (
          <Card key={g.id} className="space-y-3">
            <div className="flex items-start justify-between gap-3">
              <p className="font-semibold">{g.claim}</p>
              <Badge>{g.status}</Badge>
            </div>
            <p className="text-sm text-zinc-400">
              Severity {g.severity}/5 · {g.recommended_action}
            </p>
            {g.evidence && <p className="text-sm text-zinc-300">Evidence: {g.evidence}</p>}

            {editing === g.id ? (
              <div className="space-y-2">
                <div className="flex flex-wrap gap-2">
                  {STATUSES.map((s) => (
                    <button
                      key={s}
                      onClick={() => setStatus(s)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-medium ${
                        status === s ? "border-white text-white" : "border-line text-zinc-400"
                      }`}
                    >
                      {s}
                    </button>
                  ))}
                </div>
                <textarea
                  className="w-full rounded-xl border border-line bg-bg p-3 text-sm text-zinc-200"
                  rows={3}
                  placeholder="Paste the evidence (command output, file path, report)…"
                  value={evidence}
                  onChange={(e) => setEvidence(e.target.value)}
                />
                <div className="flex gap-2">
                  <Button onClick={() => save(g)} disabled={busy}>Save</Button>
                  <Button variant="ghost" onClick={() => setEditing(null)}>Cancel</Button>
                </div>
              </div>
            ) : (
              <Button
                variant="ghost"
                onClick={() => {
                  setEditing(g.id);
                  setStatus(g.status);
                  setEvidence(g.evidence ?? "");
                }}
              >
                Update
              </Button>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
}
