"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { PurchaseRequest } from "@/lib/types";

export default function PRListPage() {
  const [items, setItems] = useState<PurchaseRequest[]>([]);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    api<PurchaseRequest[]>("/api/v1/purchase-requests")
      .then(setItems)
      .catch((e) => setError(e.message));
  }, []);
  return (
    <div>
      <h1>Purchase Requests</h1>
      {error && <div style={{ color: "var(--danger)" }}>{error}</div>}
      <div className="card">
        <table className="table">
          <thead>
            <tr><th>Title</th><th>Department</th><th>Status</th><th>Budget</th></tr>
          </thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id}>
                <td><Link href={`/purchase-requests/${p.id}`}>{p.title}</Link></td>
                <td>{p.department}</td>
                <td><span className={`badge ${p.status}`}>{p.status}</span></td>
                <td>{p.estimated_budget} {p.currency}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {items.length === 0 && <div className="muted" style={{ padding: 20 }}>No purchase requests yet.</div>}
      </div>
    </div>
  );
}
