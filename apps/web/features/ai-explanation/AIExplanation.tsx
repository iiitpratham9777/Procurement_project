interface Breakdown {
  supplier_id: string;
  price_score: string;
  delivery_score: string;
  availability_score: string;
  payment_score: string;
  performance_score: string;
  weighted: string;
}

interface Recommendation {
  supplier_id: string;
  weighted: string;
  breakdown: Breakdown[];
  explanation?: { explanation?: string; warnings?: string[]; confidence?: number };
}

export function AIExplanation({ recommendation }: { recommendation: Recommendation }) {
  const best = recommendation.breakdown.find((b) => b.supplier_id === recommendation.supplier_id) ?? recommendation.breakdown[0];
  if (!best) return null;
  const rows = [
    { label: "Price", score: best.price_score, weight: "40%" },
    { label: "Delivery", score: best.delivery_score, weight: "20%" },
    { label: "Availability", score: best.availability_score, weight: "15%" },
    { label: "Payment Terms", score: best.payment_score, weight: "10%" },
    { label: "Performance", score: best.performance_score, weight: "15%" },
  ];
  return (
    <div className="card">
      <h2>AI Recommendation</h2>
      <div style={{ display: "flex", gap: 32, marginBottom: 12 }}>
        <div>
          <div className="label">Supplier</div>
          <div style={{ fontSize: 16 }}>{recommendation.supplier_id.slice(0, 8)}…</div>
        </div>
        <div>
          <div className="label">Weighted Score</div>
          <div style={{ fontSize: 24, fontWeight: 700, color: "var(--accent)" }}>{best.weighted}</div>
        </div>
      </div>
      <table className="table">
        <thead><tr><th>Criterion</th><th>Score</th><th>Weight</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.label}>
              <td>{r.label}</td>
              <td>{r.score}</td>
              <td>{r.weight}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {recommendation.explanation?.explanation && (
        <p style={{ marginTop: 12 }}>{recommendation.explanation.explanation}</p>
      )}
      {recommendation.explanation?.warnings?.length ? (
        <div style={{ marginTop: 12, color: "var(--warn)" }}>
          <strong>Warnings:</strong> {recommendation.explanation.warnings.join("; ")}
        </div>
      ) : null}
    </div>
  );
}
