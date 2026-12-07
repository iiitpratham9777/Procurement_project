# Threat Model

| Threat | Impact | Mitigation | Residual |
|---|---|---|---|
| Cross-tenant data access | Critical | TenantContext + repo scoping + RLS + tests | Misuse of service-role key |
| Cross-tenant vector leak | Critical | org filter + RLS on chunks; `test_cross_org_vector_search_denied` | — |
| Prompt injection in uploaded doc | High | System prompt guard + structured output + deterministic recompute + human approval | Novel phrasing beyond guard |
| Malicious file upload | High | MIME allowlist + size cap + safe parsers (pdfplumber) | 0-day in PDF parser |
| Unauthorized tool execution | Critical | RBAC on tool + `ToolExecution` audit row on every call | — |
| Forged AI recommendation | High | Deterministic argmax is source of truth; AI explanation validated then overwritten if mismatched | — |
| Credential leakage | Critical | Argon2 + JWT short TTL + no secrets in logs + env-only | Client-side token theft |
| SQL injection | High | SQLAlchemy parameterized only; no f-string SQL | — |
| Replay / duplicate workflow | Medium | Unique partial index on active runs; `start_or_resume` returns existing | Requires client retries |
| AI provider failure | Medium | Timeout + retry + step-level retry; state persisted so resume works | Prolonged outage delays completion |
| Malicious quantities/prices | High | Pydantic `Decimal` + DB CHECK constraints | — |
| Super-admin cross-tenant access | High | Super-admin uses distinct namespace; every access logged as `SUPER_ADMIN_TENANT_ACCESS` audit event | — |
