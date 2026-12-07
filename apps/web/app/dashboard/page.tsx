"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface Stats {
  total_prs: number; active_suppliers: number; pending_approvals: number;
  approved_pos: number; ai_requests: number; total_tokens: number; estimated_cost_usd: string;
}

export default function DashboardPage() {
  const [stats, setStats] = useState<Stats | null>(null);
  useEffect(() => {
    api<Stats>("/api/v1/ai-observability/usage").then(setStats).catch(() => setStats({
      total_prs: 0, active_suppliers: 0, pending_approvals: 0,
      approved_pos: 0, ai_requests: 0, total_tokens: 0, estimated_cost_usd: "0",
    }));
  }, []);
  const s = stats;
  return (
    <div>
      <h1>Dashboard</h1>
      <div className="grid grid-4">
        <Stat label="Purchase Requests" value={s?.total_prs ?? "—"} />
        <Stat label="Active Suppliers" value={s?.active_suppliers ?? "—"} />
        <Stat label="Pending Approvals" value={s?.pending_approvals ?? "—"} />
        <Stat label="Approved POs" value={s?.approved_pos ?? "—"} />
        <Stat label="AI Requests" value={s?.ai_requests ?? "—"} />
        <Stat label="Total Tokens" value={s?.total_tokens ?? "—"} />
        <Stat label="Est. AI Cost" value={s ? `$${s.estimated_cost_usd}` : "—"} />
      </div>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="stat">
      <div className="label">{label}</div>
      <div className="value">{value}</div>
    </div>
  );
}
