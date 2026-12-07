"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";

interface PO { id: string; po_number: string; status: string; total_amount: string; currency: string; }

export default function POPage() {
  const [items, setItems] = useState<PO[]>([]);
  const load = () => api<PO[]>("/api/v1/purchase-orders").then(setItems).catch(() => {});
  useEffect(() => { load(); }, []);

  const finalize = async (id: string) => {
    await api(`/api/v1/purchase-orders/${id}/finalize`, { method: "POST" });
    load();
  };

  return (
    <div>
      <h1>Purchase Orders</h1>
      <div className="card">
        <table className="table">
          <thead><tr><th>PO #</th><th>Status</th><th>Total</th><th></th></tr></thead>
          <tbody>
            {items.map((p) => (
              <tr key={p.id}>
                <td>{p.po_number}</td>
                <td><span className={`badge ${p.status === "FINAL" ? "APPROVED" : "DRAFT"}`}>{p.status}</span></td>
                <td>{p.total_amount} {p.currency}</td>
                <td>{p.status === "DRAFT" && (
                  <button className="btn btn-primary" onClick={() => finalize(p.id)}>Finalize</button>
                )}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
