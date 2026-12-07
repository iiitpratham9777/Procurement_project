"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import type { PurchaseRequest, WorkflowRun } from "@/lib/types";
import { AIExplanation } from "@/features/ai-explanation/AIExplanation";
import { WorkflowTimeline } from "@/features/workflows/WorkflowTimeline";

export default function PRDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [pr, setPr] = useState<PurchaseRequest | null>(null);
  const [wf, setWf] = useState<WorkflowRun | null>(null);
  const [wfError, setWfError] = useState<string | null>(null);

  useEffect(() => {
    api<PurchaseRequest>(`/api/v1/purchase-requests/${id}`).then(setPr);
    api<{ id: string }[] | { id: string }>(`/api/v1/workflows/by-pr/${id}`)
      .then((r) => {
        const runId = Array.isArray(r) ? r[0]?.id : (r as { id: string })?.id;
        if (runId) return api<WorkflowRun>(`/api/v1/workflows/${runId}`).then(setWf);
      })
      .catch((e) => setWfError(e.message));
  }, [id]);

  if (!pr) return <div>Loading…</div>;

  return (
    <div style={{ display: "grid", gap: 20 }}>
      <div>
        <h1>{pr.title} <span className={`badge ${pr.status}`}>{pr.status}</span></h1>
        <div className="muted">{pr.department} · {pr.estimated_budget} {pr.currency}</div>
      </div>
      <div className="grid grid-2">
        <div className="card">
          <h2>Items</h2>
          <table className="table">
            <thead><tr><th>Product</th><th>Qty</th><th>Unit Price</th></tr></thead>
            <tbody>
              {pr.items.map((it) => (
                <tr key={it.id}>
                  <td>{it.product_name}</td>
                  <td>{it.quantity}</td>
                  <td>{it.estimated_unit_price}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="card">
          <h2>Workflow</h2>
          {wf ? <WorkflowTimeline run={wf} /> :
            <div className="muted">{wfError ?? "No workflow started yet."}</div>}
        </div>
      </div>
      {wf?.state && (wf.state as Record<string, unknown>).recommendation ? (
        <AIExplanation recommendation={(wf.state as Record<string, unknown>).recommendation as never} />
      ) : null}
    </div>
  );
}
