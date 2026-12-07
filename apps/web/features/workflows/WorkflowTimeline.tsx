import type { WorkflowRun } from "@/lib/types";

const STEPS = [
  "validate_request", "extract_documents", "calculate_financials",
  "retrieve_policies", "verify_policy", "retrieve_suppliers",
  "compare_suppliers", "generate_recommendation", "human_approval",
  "generate_draft_po", "human_confirm", "finalize_po",
];

export function WorkflowTimeline({ run }: { run: WorkflowRun }) {
  return (
    <div style={{ display: "grid", gap: 6 }}>
      {STEPS.map((name) => {
        const step = run.steps.find((s) => s.step_name === name);
        const status = step?.status ?? "PENDING";
        const icon = status === "COMPLETED" ? "✓" : status === "RUNNING" ? "●" :
          status === "FAILED" ? "✕" : "○";
        const color = status === "COMPLETED" ? "var(--success)" :
          status === "RUNNING" ? "var(--accent)" :
          status === "FAILED" ? "var(--danger)" : "var(--muted)";
        return (
          <div key={name} style={{ display: "flex", gap: 10, alignItems: "center" }}>
            <span style={{ color, width: 16 }}>{icon}</span>
            <span>{name.replace(/_/g, " ")}</span>
            {step?.completed_at && <span className="muted" style={{ fontSize: 12 }}>
              {new Date(step.completed_at).toLocaleTimeString()}
            </span>}
            {step?.error && <span style={{ color: "var(--danger)", fontSize: 12 }}>{step.error}</span>}
          </div>
        );
      })}
    </div>
  );
}
