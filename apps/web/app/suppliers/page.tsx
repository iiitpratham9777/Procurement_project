"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Supplier } from "@/lib/types";

export default function SuppliersPage() {
  const [items, setItems] = useState<Supplier[]>([]);
  const [q, setQ] = useState("");
  useEffect(() => {
    api<Supplier[]>(`/api/v1/suppliers?q=${encodeURIComponent(q)}`).then(setItems).catch(() => {});
  }, [q]);
  return (
    <div>
      <h1>Suppliers</h1>
      <input className="input" placeholder="Search…" value={q} onChange={(e) => setQ(e.target.value)}
        style={{ marginBottom: 16, maxWidth: 320 }} />
      <div className="card">
        <table className="table">
          <thead><tr><th>Name</th><th>Rating</th><th>Delivery %</th><th>Risk</th></tr></thead>
          <tbody>
            {items.map((s) => (
              <tr key={s.id}>
                <td>{s.name}</td><td>{s.rating}</td>
                <td>{s.delivery_performance}</td><td>{s.risk_level}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
