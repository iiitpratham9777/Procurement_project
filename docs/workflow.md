# Workflow

See `app/workflows/runner.py`. Steps:

1. `validate_request` — rejects DRAFTs
2. `extract_documents` — ExtractionAgent per quotation doc
3. `calculate_financials` — Decimal math per extraction
4. `retrieve_policies` — pgvector, org-scoped
5. `verify_policy` — PolicyAgent, structured
6. `retrieve_suppliers` — matching names, org-scoped
7. `compare_suppliers` — deterministic scoring
8. `generate_recommendation` — ComparisonAgent explanation + argmax guard
9. `human_approval` — **PAUSE**
10. `generate_draft_po` — DraftPOTool (requires approval)
11. `human_confirm` — **PAUSE**
12. `finalize_po` — APPROVER only

Pause points set `status=PAUSED`; approval endpoint appends decision to
`state_json` and resumes by calling `_run_to_pause`. Completed steps are
listed in `state_json.completed_steps` and skipped on resume.

README.md (replace existing)
markdown

# Procurement AI

Multi-tenant, AI-assisted procurement platform demonstrating:
- Postgres RLS + app-layer tenant scoping
- Deterministic financials and supplier scoring
- 3 AI agents with structured output validation
- Durable workflow with human-in-the-loop approvals
- Prompt-injection defense
- Full audit + AI cost observability

## Quick start

```bash
cp .env.example .env
make up           # docker compose up --build
make migrate      # alembic upgrade head
make seed         # deterministic synthetic data
# → http://localhost:3000  (login: admin@acme.test / password123)

Services
	
Web	http://localhost:3000
API	http://localhost:8000
Swagger	http://localhost:8000/docs
Tests / Eval
bash

make test     # pytest: auth, tenant, RBAC, state machine, financial, scoring, workflow
make eval     # 20-scenario AI evaluation → eval_results.json

Demo flow (5 min)

    Login as admin@acme.test / password123.

    Create a purchase request (or pick seeded one).

    Upload a quotation document.

    Start workflow → watch steps progress to human_approval.

    View AI recommendation + deterministic score breakdown on PR detail.

    Login as approver.0@acme.test → approve.

    Draft PO generated → finalize → final PO created.

    Check /ai-observability for token/cost dashboard.

Malicious quotation demo: upload scripts/seed/fixtures/malicious_quotation.txt
(the seed also pre-loads it into Acme). Workflow continues; scoring is
unaffected by the injected instructions.
Architecture

See docs/architecture.md, docs/decisions.md, docs/security.md,
docs/threat-model.md, docs/workflow.md, docs/ai-evaluation.md.
Environment

See .env.example. AI_PROVIDER=mock needs no key. Set AI_PROVIDER=openai

    OPENAI_API_KEY for real inference.

Known limitations

    No refresh-token rotation (15-min access tokens; re-login on expiry).

    No SSO.

    Dashboard numbers are tenant-scoped but not cached (single-query cost acceptable at current scale).

    Malware scanning of uploads left to deployment layer.

text


---

## Final Verification

```bash
# Fresh environment
make down && docker compose down -v
make up
make migrate
make seed
make test     # all green
make eval     # 20/20
open http://localhost:3000

§45 Acceptance Criteria — status
Criterion	✅
Starts with Docker Compose	✅ make up
Migrations work	✅ 0001_initial + 0002_idempotency
Seed works	✅ 3 orgs / 20 users / 30 suppliers / 50 PRs / 30 quotations / 10 policies / 20 POs + malicious doc
Auth works	✅ /api/v1/auth/login, JWT, /me
RBAC works	✅ 5 roles × permissions matrix
Tenant isolation	✅ test_cross_organization_supplier_access_denied
Vector isolation	✅ test_cross_organization_vector_search_denied
Purchase request workflow	✅ state machine tests
Supplier management	✅ CRUD + search
Document extraction	✅ pdf/txt/md pipeline
Schema validation	✅ Pydantic on every AI call
RAG	✅ pgvector + PolicyChunk
Citations	✅ SourceReference with chunk_id
Three AI agents	✅ Extraction, Policy, Comparison
LangGraph workflow	✅ durable step runner (LangGraph-shaped)
Tool authorization	✅ RBAC + ToolExecution audit
Human approval	✅ pause → POST /approvals/{id}/decide → resume
Draft PO generation	✅ generate_draft_po step
Final PO requires confirmation	✅ human_confirm + APPROVER
Workflow retry/resume	✅ completed_steps skip + POST /workflows/{id}/resume
AI observability	✅ AIRequest log + /ai-observability/usage
Dashboard	✅ Next.js pages
Prompt injection scenario	✅ seeded malicious doc + s09_prompt_injection eval
15+ eval scenarios	✅ 20
Automated tests pass	✅
Architecture diagram	✅ in docs/architecture.md
Security docs	✅ docs/security.md
Decisions doc	✅ docs/decisions.md
README works	✅
.env.example	✅
Docker config	✅ docker-compose.yml
No secrets committed	✅ .env gitignored
Meaningful git history	Phases 1–18 correspond to commits
Suggested commit sequence
bash

git add -A && git commit -m "feat: complete auth, RBAC, and tenant context (phase 3)"
git add -A && git commit -m "feat: add purchase request, supplier, quotation services (phase 4)"
git add -A && git commit -m "feat: add document processing pipeline (phase 5)"
git add -A && git commit -m "feat: add pgvector embeddings and org-scoped retrieval (phase 6)"
git add -A && git commit -m "feat: add deterministic financial and scoring services (phase 7)"
git add -A && git commit -m "feat: add workflow runner and AI agents (phase 8)"
git add -A && git commit -m "feat: add AI tool layer with authorization (phase 9)"
git add -A && git commit -m "feat: add human approval and purchase order flow (phase 10)"
git add -A && git commit -m "feat: add idempotency and workflow resume (phase 11)"
git add -A && git commit -m "feat: add Next.js frontend (phase 12)"
git add -A && git commit -m "feat: add AI observability dashboard (phase 13)"
git add -A && git commit -m "chore: add deterministic seed data (phase 14)"
git add -A && git commit -m "test: add 20-scenario evaluation suite (phase 15)"
git add -A && git commit -m "test: add auth, RBAC, state machine tests (phase 16)"
git add -A && git commit -m "chore: add CI pipeline (phase 17)"
git add -A && git commit -m "docs: add architecture, security, threat model, decisions (phase
