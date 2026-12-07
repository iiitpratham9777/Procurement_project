"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface Pending { id: string; purchase_request_id: string; workflow_run_id: string | null; }

export default function ApprovalsPage() {
  const [items, setItems] = useState<Pending[]>([]);
  const [comment, setComment] = useState("");
  const refresh = () => api<Pending[]>("/api/v1/approvals/pending").then(setItems).catch(() => {});
  useEffect(() => { refresh(); }, []);

  const decide = async (id: string, decision: "APPROVED" | "REJECTED") => {
    await api(`/api/v1/approvals/${id}/decide`, {
      method: "POST", json: { decision, comment },
    });
    setComment("");
    refresh();
  };

  return (
    <div>
      <h1>Pending Approvals</h1>
      <div className="card">
        {items.length === 0 && <div className="muted">No pending approvals.</div>}
        {items.map((p) => (
          <div key={p.id} style={{ padding: 12, borderBottom: "1px solid var(--border)" }}>
            <div>PR: {p.purchase_request_id.slice(0, 8)}…</div>
            <input className="input" placeholder="Comment" value={comment}
              onChange={(e) => setComment(e.target.value)} style={{ marginTop: 8 }} />
            <div style={{ marginTop: 8, display: "flex", gap: 8 }}>
              <button className="btn btn-primary" onClick={() => decide(p.id, "APPROVED")}>Approve</button>
              <button className="btn btn-danger" onClick={() => decide(p.id, "REJECTED")}>Reject</button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
