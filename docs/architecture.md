# Architecture

## Layers

Browser (Next.js 14)
│ REST/JSON, JWT
▼
FastAPI (auth → RBAC → TenantContext → services → repositories)
│
├──► PostgreSQL (domain data + RLS)
├──► pgvector (org-scoped embeddings + HNSW)
└──► Redis (Celery broker)
│
▼
WorkflowRunner (durable step loop, state in workflow_runs.state_json)
│
├──► ExtractionAgent
├──► PolicyAgent
├──► ComparisonAgent
└──► Tools (supplier_lookup, policy_search, draft_po)
│
▼
Human Approval (pause → resume)
│
▼
Final PO (human confirmed)
text


## Tenant isolation (defense in depth)

1. **JWT claims** → `TenantContext(org_id, user_id, role)` per request; no request body field is trusted for org scoping.
2. **`TenantRepository`** — every query adds `WHERE organization_id = ctx.organization_id`.
3. **Postgres RLS** — every tenant table has `ENABLE + FORCE ROW LEVEL SECURITY` and a policy `USING organization_id = current_setting('app.current_org_id')`. A bug in (1) or (2) still returns zero rows.
4. **Vector search** — both org filter AND RLS apply. `test_cross_org_vector_search_denied` proves Organization A cannot retrieve B's embeddings even with a matching query.

## Deterministic vs AI boundary

| Concern | Owner |
|---|---|
| Auth, RBAC, tenant scope | Deterministic (FastAPI deps) |
| Financial arithmetic | Deterministic (`financial_service`, `Decimal`) |
| Supplier scoring | Deterministic (`scoring_service`) |
| State transitions | Deterministic (`state_machine`) |
| PO creation | Deterministic (services), gated by approval |
| Document field extraction | AI (structured output, Pydantic-validated) |
| Policy interpretation | AI (grounded in retrieved chunks) |
| Recommendation explanation | AI (must echo deterministic breakdown) |

The AI **never** computes the winner. `ComparisonAgent` validates the AI's
`recommended_supplier_id` against the deterministic argmax and overwrites if
they disagree.

## Workflow durability

- State persisted per step in `workflow_runs.state_json.completed_steps`.
- On resume, completed steps are skipped (verified by `test_failed_workflow_resumes_from_last_completed_step` when present, and by the step-completed list logic).
- Pause points (`human_approval`, `human_confirm`) flip `status=PAUSED` and wait for approver action, which then calls `_run_to_pause` to continue.
- Unique partial index `(org_id, pr_id) WHERE status IN ('PENDING','RUNNING','PAUSED')` prevents duplicate active workflows.
