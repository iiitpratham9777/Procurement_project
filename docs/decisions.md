# Architectural Decisions

## Why FastAPI?
Async-native, Pydantic v2 integration gives us typed request/response with
zero glue, and dependency injection maps cleanly to `TenantContext`/`require(permission)`
guards. Also gives us free OpenAPI which the frontend can be generated from.

## Why PostgreSQL + pgvector (not a separate vector DB)?
One database = one backup target, one transaction scope, and RLS applies
uniformly to relational and vector tables. At scale we'd add Qdrant, but for
~1M chunks pgvector HNSW is within latency budget. The cost of running two
systems early would be higher than the migration cost later.

## Why LangGraph (conceptually) but a custom durable runner?
LangGraph's persistent checkpointer is heavyweight for our graph shape and
version-sensitive. The workflow is a **linear list of named steps** with
pause points — a Postgres-backed state machine is simpler and equally
resumable. LangGraph's ideas (typed state, node isolation, checkpointing)
are preserved; we just don't take the dependency. If we needed branching
graph shapes with arbitrary conditions we'd switch to LangGraph directly.

## Why Celery over an in-process background task?
Document parsing, embedding, and workflows must survive process restarts and
be observably queued. Celery + Redis is boring and battle-tested.

## Why deterministic financials?
LLMs are not calculators. Every quote's subtotal/tax/total is computed in
Python with `Decimal` and 2-decimal quantization. `test_rounding_half_up`
guards this. If AI extraction disagrees with deterministic recalculation,
the deterministic value wins and the discrepancy is flagged.

## Why human-in-the-loop?
Procurement is fiduciary. Approver must see the breakdown and can override
the AI. No AI output can transition a PR to APPROVED or a PO to FINAL — only
an `APPROVER` role can, via a distinct endpoint with `SELECT ... FOR UPDATE`.

## Why `organization_id` on every row AND RLS?
Defense in depth. The RLS policy means a bug in application code that
forgets `.where(organization_id=...)` returns zero rows, not another tenant's
data. The cost (one ALTER per table) is trivial.

## Why synthetic data?
No real vendors, no PII, safe for public demos. Deterministic seed (`random.seed(42)`)
ensures reproducible eval baselines.

## Intentionally skipped
- Refresh tokens (single 15m access token; refresh would be next).
- OAuth/SSO (out of scope).
- File virus scanning (ClamAV integration is a deployment concern).
- Rate limiting (described, hookable, but not tuned per-endpoint).
- Per-org custom weights UI (weights service supports it; UI defers).

## At 10x scale
- Split Celery queues: `workflow`, `embedding`, `extraction`.
- Read replica for dashboard queries.
- Move workflow to Temporal for arbitrary branching.
- Per-org rate limits and per-org AI budget caps.
- Dedicated vector DB if chunk count > 10M.
