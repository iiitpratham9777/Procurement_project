"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Usage = {
  total_prs: number; active_suppliers: number; pending_approvals: number;
  approved_pos: number; ai_requests: number; total_tokens: number; estimated_cost_usd: string;
};

export default function AIObsPage() {
  const [data, setData] = useState<Usage | null>(null);
  useEffect(() => { api<Usage>("/api/v1/ai-observability/usage").then(setData).catch(() => {}); }, []);
  if (!data) return <div>Loading…</div>;
  return (
    <div>
      <h1>AI Observability</h1>
      <div className="grid grid-4">
        <div className="stat"><div className="label">AI Requests</div><div className="value">{data.ai_requests}</div></div>
        <div className="stat"><div className="label">Total Tokens</div><div className="value">{data.total_tokens}</div></div>
        <div className="stat"><div className="label">Est. Cost (USD)</div><div className="value">${data.estimated_cost_usd}</div></div>
        <div className="stat"><div className="label">Active Suppliers</div><div className="value">{data.active_suppliers}</div></div>
      </div>
    </div>
  );
}
