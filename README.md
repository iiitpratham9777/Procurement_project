# Procurement AI — Multi-Tenant Procurement & Supplier Management Platform

A portfolio-grade AI-powered procurement and supplier-management platform assembled from the supplied Phasewise implementation .

## Stack

- Frontend: Next.js 14, React 18, TypeScript
- API: FastAPI, Python 3.12, Pydantic v2
- Database: PostgreSQL 16 + pgvector
- Queue/cache: Redis + Celery
- Workflow: DB-backed durable workflow runner with the agent/workflow structure from the supplied design
- AI: mock provider by default; OpenAI can be enabled through environment variables
- Documents: PDF/TXT/Markdown parsing, chunking, embeddings and tenant-scoped retrieval
- Security: JWT, RBAC, tenant-scoped repositories, PostgreSQL RLS
- Testing: pytest and deterministic evaluation fixtures

## Repository layout

```text
procurement-ai/
├── apps/
│   ├── api/                 # FastAPI backend
│   └── web/                 # Next.js frontend
├── scripts/
│   ├── seed/                # deterministic synthetic data
│   └── dev/                 # local development helpers
├── docs/                    # architecture/security/evaluation docs
├── docker/                  # API and web images
├── .github/workflows/       # CI
├── docker-compose.yml
├── Makefile
└── .env.example
```

## Quick start with Docker

Docker Desktop / Docker Engine is required.

```bash
cp .env.example .env
make up
make migrate
make seed
```

On Windows PowerShell, use Docker Compose directly (GNU Make is not required):

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
docker compose up -d --build
docker compose exec api alembic upgrade head
docker compose exec api python /app/scripts/seed/seed.py
```

Keep `AI_PROVIDER=mock` for an offline development setup. To use Groq, set
`AI_PROVIDER=groq`, add your key to `GROQ_API_KEY`, and set `GROQ_MODEL` in `.env`.
The Groq integration uses Groq's OpenAI-compatible chat endpoint; embeddings remain
deterministic mock embeddings. Never commit `.env` or API keys.

Open:

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Swagger: http://localhost:8000/docs

## Run tests

```bash
make test
```

The test helper creates an isolated `procurement_test` database so the main development database is not used by the test suite.

## AI provider

The default provider is deterministic/mock:

```dotenv
AI_PROVIDER=mock
```

For live OpenAI inference:

```dotenv
AI_PROVIDER=openai
OPENAI_API_KEY=your-key
LLM_MODEL=gpt-4o-mini
```

For Groq chat inference:

```dotenv
AI_PROVIDER=groq
GROQ_API_KEY=your-key
GROQ_MODEL=llama-3.3-70b-versatile
```

Do not commit `.env` or API keys.

## Seed data

The seed script creates deterministic synthetic organizations, users, suppliers, purchase requests, quotations, policy documents, approvals and purchase orders. It also includes a prompt-injection quotation fixture for evaluation.

## Main workflow

1. User creates a purchase request.
2. Supplier quotations/documents are uploaded.
3. Documents are parsed, chunked and embedded.
4. Quotation fields are validated into structured schemas.
5. Financial calculations are performed deterministically with `Decimal`.
6. Procurement policies are retrieved with tenant isolation.
7. Policy compliance is checked by the policy agent.
8. Supplier candidates receive deterministic scores.
9. The comparison agent explains the deterministic recommendation.
10. Human approval is required.
11. A draft purchase order is generated.
12. Human confirmation is required before finalization.
13. Audit and AI-usage records are retained.

Employee
   ↓
Purchase Request
   ↓
Supplier Quotations / Documents
   ↓
Document Processing
   ↓
RAG / Knowledge Retrieval
   ↓
Policy Compliance
   ↓
Supplier Comparison & Scoring
   ↓
AI Explanation
   ↓
Human Approval
   ↓
Purchase Order
   ↓
Audit Trail
## Important implementation rule

The LLM is not the source of truth for money, supplier scoring, authorization, tenant selection or PO finalization. Those operations are enforced by deterministic backend services and human approval gates.

## Verification

The supplied implementation material defines 18 phases and acceptance criteria covering database migrations, authentication/RBAC, tenant isolation, procurement CRUD, document processing, pgvector retrieval, deterministic scoring, workflow execution, tool authorization, approvals/POs, retries/resume, frontend pages, observability, seed data, evaluations, tests, CI and documentation.

See `docs/architecture.md`, `docs/security.md`, `docs/threat-model.md`, `docs/ai-evaluation.md`, and `docs/workflow.md`.
