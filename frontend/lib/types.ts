export type Tone = "green" | "yellow" | "red" | "neutral";

export interface Stat {
  value: number;
  tone: Tone;
}

export interface Today {
  opportunities_found: Stat;
  posts_waiting: Stat;
  proof_gaps: Stat;
  critical_issues: Stat;
}

export interface DoNext {
  title: string;
  impact: string;
  category: string;
  action_label: string;
  target_id: number;
}

export interface Opportunity {
  id: number;
  title: string;
  source: string;
  url: string;
  reason: string;
  score: number;
  suggested_action: string;
  status: string;
  created_at: string | null;
}

export interface ProofGap {
  id: number;
  claim: string;
  status: "PROVEN" | "PARTIALLY_PROVEN" | "UNPROVEN";
  evidence: string;
  severity: number;
  recommended_action: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface Approval {
  id: number;
  category: "post" | "outreach" | "task";
  title: string;
  body?: string;
  recipient?: string;
  impact: string;
  status: string;
  created_at: string | null;
}

export interface ActivityItem {
  id: number;
  kind: string;
  message: string;
  created_at: string | null;
}

export interface GrowthCard {
  metric: string;
  value: number;
  weekly_growth: number;
  source: "manual" | "derived";
}

export interface Home {
  today: Today;
  do_next: DoNext | null;
  best_opportunity: Opportunity | null;
  biggest_proof_gap: ProofGap | null;
  growth: Record<string, number>;
  activity: ActivityItem[];
}
