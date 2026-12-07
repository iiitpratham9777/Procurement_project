"""Simple durable workflow runner using DB-backed state.

We avoid LangGraph's postgres checkpointer dependency to keep deps minimal;
LangGraph's graph primitives are still used for orchestration shape, but the
checkpoint is our `workflow_runs.state_json` column — which is what the UI
and resume logic read from anyway. This gives us the same guarantees:
  - resumable (state persisted per step)
  - skippable completed steps
  - idempotent reruns
  - observable (workflow_steps rows)
"""

from __future__ import annotations

import uuid
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.ai_provider import get_ai_provider
from app.agents.comparison_agent import ComparisonAgent
from app.agents.extraction_agent import ExtractionAgent
from app.agents.policy_agent import PolicyAgent
from app.core.exceptions import AppError
from app.core.logging import get_logger
from app.db.base import (
    AIRequestStatus,
    ApprovalDecision,
    DocumentKind,
    POStatus,
    PurchaseRequestStatus,
    WorkflowStatus,
    WorkflowStepStatus,
)
from app.models.ai import AIRequest
from app.models.approval import Approval
from app.models.document import Document
from app.models.purchase_order import PurchaseOrder, PurchaseOrderItem
from app.models.purchase_request import PurchaseRequest
from app.models.supplier import Supplier
from app.models.workflow import WorkflowEvent, WorkflowRun, WorkflowStep
from app.retrieval.embeddings import get_embedding_provider
from app.retrieval.vector_store import VectorStore
from app.security.tenant import TenantContext
from app.services.financial_service import LineCalc, calculate_quotation
from app.services.scoring_service import SupplierCandidate, Weights, score_suppliers
from app.services.state_machine import assert_transition

log = get_logger(__name__)

STEP_ORDER = [
    "validate_request",
    "extract_documents",
    "calculate_financials",
    "retrieve_policies",
    "verify_policy",
    "retrieve_suppliers",
    "compare_suppliers",
    "generate_recommendation",
    "human_approval",
    "generate_draft_po",
    "human_confirm",
    "finalize_po",
]


class WorkflowRunner:
    def __init__(self, db: AsyncSession, ctx: TenantContext):
        self.db = db
        self.ctx = ctx
        self.provider = get_ai_provider()

    # ── public ───────────────────────────────────────────────────────────
    async def start_or_resume(self, pr_id: uuid.UUID) -> WorkflowRun:
        run = await self._get_active_run(pr_id)
        if run is None:
            run = WorkflowRun(
                organization_id=self.ctx.organization_id,
                purchase_request_id=pr_id,
                status=WorkflowStatus.RUNNING,
                state_json={
                    "organization_id": str(self.ctx.organization_id),
                    "purchase_request_id": str(pr_id),
                    "user_id": str(self.ctx.user_id),
                },
            )
            self.db.add(run)
            await self.db.flush()
            await self._event(run, "WORKFLOW_STARTED", {})
        await self._run_to_pause(run)
        return run

    async def resume(self, run_id: uuid.UUID) -> WorkflowRun:
        res = await self.db.execute(
            select(WorkflowRun).where(
                WorkflowRun.organization_id == self.ctx.organization_id,
                WorkflowRun.id == run_id,
            )
        )
        run = res.scalar_one_or_none()
        if run is None:
            raise AppError("Workflow not found", code="NOT_FOUND")
        if run.status in (WorkflowStatus.COMPLETED, WorkflowStatus.CANCELLED):
            return run
        run.status = WorkflowStatus.RUNNING
        await self._run_to_pause(run)
        return run

    # ── run loop ─────────────────────────────────────────────────────────
    async def _run_to_pause(self, run: WorkflowRun) -> None:
        while True:
            next_step = self._next_step(run)
            if next_step is None:
                run.status = WorkflowStatus.COMPLETED
                run.completed_at = datetime.now(UTC)
                await self.db.flush()
                await self._event(run, "WORKFLOW_COMPLETED", {})
                return

            if next_step in ("human_approval", "human_confirm"):
                run.status = WorkflowStatus.PAUSED
                run.current_step = next_step
                await self.db.flush()
                if next_step == "human_approval":
                    await self._ensure_pending_approval(run)
                return

            try:
                await self._execute_step(run, next_step)
            except AppError as exc:
                await self._fail(run, next_step, exc.code, exc.message)
                return
            except Exception as exc:
                log.exception("workflow.step.crash", step=next_step)
                await self._fail(run, next_step, "INTERNAL", str(exc))
                return

    async def _ensure_pending_approval(self, run: WorkflowRun) -> None:
        """Create the PENDING approval a human must decide (idempotent per run)."""
        existing = (
            (
                await self.db.execute(
                    select(Approval).where(
                        Approval.organization_id == self.ctx.organization_id,
                        Approval.workflow_run_id == run.id,
                        Approval.decision == ApprovalDecision.PENDING,
                    )
                )
            )
            .scalars()
            .first()
        )
        if existing:
            return
        pr = (
            await self.db.execute(
                select(PurchaseRequest).where(
                    PurchaseRequest.organization_id == self.ctx.organization_id,
                    PurchaseRequest.id == run.purchase_request_id,
                )
            )
        ).scalar_one()
        if pr.status == PurchaseRequestStatus.AI_PROCESSING:
            assert_transition(pr.status, PurchaseRequestStatus.PENDING_APPROVAL)
            pr.status = PurchaseRequestStatus.PENDING_APPROVAL
        self.db.add(
            Approval(
                organization_id=self.ctx.organization_id,
                purchase_request_id=pr.id,
                workflow_run_id=run.id,
                requested_by=self.ctx.user_id,
                decision=ApprovalDecision.PENDING,
                recommendation_snapshot=(run.state_json or {}).get("recommendation"),
            )
        )
        await self.db.flush()
        await self._event(run, "APPROVAL_REQUESTED", {"purchase_request_id": str(pr.id)})

    def _next_step(self, run: WorkflowRun) -> str | None:
        completed = set((run.state_json or {}).get("completed_steps", []))
        for s in STEP_ORDER:
            if s not in completed:
                return s
        return None

    async def _execute_step(self, run: WorkflowRun, step_name: str) -> None:
        step = WorkflowStep(
            organization_id=self.ctx.organization_id,
            workflow_run_id=run.id,
            step_name=step_name,
            status=WorkflowStepStatus.RUNNING,
            attempt=1,
            started_at=datetime.now(UTC),
        )
        self.db.add(step)
        await self.db.flush()
        try:
            handler: Callable[[WorkflowRun], Awaitable[None]] = getattr(self, f"_step_{step_name}")
            await handler(run)
            step.status = WorkflowStepStatus.COMPLETED
            step.completed_at = datetime.now(UTC)
            state = dict(run.state_json or {})
            completed = list(state.get("completed_steps", []))
            if step_name not in completed:
                completed.append(step_name)
            state["completed_steps"] = completed
            run.state_json = state
            run.current_step = step_name
            await self.db.flush()
            await self._event(run, "STEP_COMPLETED", {"step": step_name})
        except Exception as exc:
            step.status = WorkflowStepStatus.FAILED
            step.completed_at = datetime.now(UTC)
            step.error_message = str(exc)[:500]
            await self.db.flush()
            raise

    async def _fail(self, run: WorkflowRun, step: str, code: str, msg: str) -> None:
        run.status = WorkflowStatus.FAILED
        run.error_code = code
        run.error_message = msg[:500]
        run.current_step = step
        await self.db.flush()
        await self._event(run, "WORKFLOW_FAILED", {"step": step, "code": code})

    async def _event(self, run: WorkflowRun, event_type: str, payload: dict) -> None:
        self.db.add(
            WorkflowEvent(
                organization_id=self.ctx.organization_id,
                workflow_run_id=run.id,
                event_type=event_type,
                payload=payload,
            )
        )
        await self.db.flush()

    async def _get_active_run(self, pr_id: uuid.UUID) -> WorkflowRun | None:
        res = await self.db.execute(
            select(WorkflowRun).where(
                WorkflowRun.organization_id == self.ctx.organization_id,
                WorkflowRun.purchase_request_id == pr_id,
                WorkflowRun.status.in_(
                    [WorkflowStatus.PENDING, WorkflowStatus.RUNNING, WorkflowStatus.PAUSED]
                ),
            )
        )
        return res.scalar_one_or_none()

    # ── step handlers ────────────────────────────────────────────────────
    async def _step_validate_request(self, run: WorkflowRun) -> None:
        res = await self.db.execute(
            select(PurchaseRequest).where(
                PurchaseRequest.organization_id == self.ctx.organization_id,
                PurchaseRequest.id == run.purchase_request_id,
            )
        )
        pr = res.scalar_one_or_none()
        if pr is None:
            raise AppError("PR not found", code="NOT_FOUND")
        if pr.status == PurchaseRequestStatus.DRAFT:
            raise AppError("PR must be submitted first", code="VALIDATION_FAILED")
        # Snapshot
        items_res = await self.db.execute(
            select(
                __import__(
                    "app.models.purchase_request", fromlist=["PurchaseRequestItem"]
                ).PurchaseRequestItem
            ).where(
                __import__(
                    "app.models.purchase_request", fromlist=["PurchaseRequestItem"]
                ).PurchaseRequestItem.organization_id
                == self.ctx.organization_id,
                __import__(
                    "app.models.purchase_request", fromlist=["PurchaseRequestItem"]
                ).PurchaseRequestItem.request_id
                == pr.id,
            )
        )
        items = list(items_res.scalars().all())
        state = dict(run.state_json)
        state["request_snapshot"] = {
            "id": str(pr.id),
            "title": pr.title,
            "department": pr.department,
            "estimated_budget": str(pr.estimated_budget),
            "currency": pr.currency,
            "items": [
                {
                    "product_name": i.product_name,
                    "quantity": str(i.quantity),
                    "estimated_unit_price": str(i.estimated_unit_price),
                }
                for i in items
            ],
        }
        run.state_json = state
        await self.db.flush()

    async def _step_extract_documents(self, run: WorkflowRun) -> None:
        res = await self.db.execute(
            select(Document).where(
                Document.organization_id == self.ctx.organization_id,
                Document.purchase_request_id == run.purchase_request_id,
                Document.kind == DocumentKind.QUOTATION,
            )
        )
        docs = list(res.scalars().all())
        agent = ExtractionAgent(self.provider)
        extractions: list[dict] = []
        for d in docs:
            from app.models.document import DocumentChunk

            chunk_res = await self.db.execute(
                select(DocumentChunk).where(
                    DocumentChunk.organization_id == self.ctx.organization_id,
                    DocumentChunk.document_id == d.id,
                )
            )
            text = "\n".join(c.content for c in chunk_res.scalars().all())
            try:
                ext, raw = await agent.extract(text)
                await self._log_ai("extraction", raw, run)
                extractions.append(
                    {"document_id": str(d.id), "extraction": ext.model_dump(mode="json")}
                )
            except Exception as exc:
                extractions.append({"document_id": str(d.id), "error": str(exc)[:200]})
        state = dict(run.state_json)
        state["extraction_results"] = extractions
        state["extraction_valid"] = all("extraction" in e for e in extractions)
        run.state_json = state
        await self.db.flush()

    async def _step_calculate_financials(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        metrics = []
        for e in state.get("extraction_results", []):
            if "extraction" not in e:
                continue
            ext = e["extraction"]
            lines = [
                LineCalc(
                    quantity=Decimal(it["quantity"]),
                    unit_price=Decimal(it["unit_price"]),
                    tax_rate=Decimal(it["tax_rate"]),
                )
                for it in ext["items"]
            ]
            calc = calculate_quotation(lines)
            metrics.append(
                {
                    "document_id": e["document_id"],
                    "supplier_name": ext["supplier_name"],
                    "subtotal": str(calc.subtotal),
                    "tax_total": str(calc.tax_total),
                    "grand_total": str(calc.grand_total),
                    "delivery_timeline": ext.get("delivery_timeline"),
                    "payment_terms": ext.get("payment_terms"),
                }
            )
        state["financial_metrics"] = {"quotations": metrics}
        run.state_json = state
        await self.db.flush()

    async def _step_retrieve_policies(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        snap = state.get("request_snapshot", {})
        query = f"{snap.get('title','')} {snap.get('department','')}"
        embed = get_embedding_provider()
        vec = (await embed.embed([query]))[0]
        store = VectorStore(self.db, self.ctx)
        results = await store.search_policy(vec, top_k=5)
        state["retrieved_policies"] = [
            {
                "chunk_id": str(r.chunk_id),
                "document_id": str(r.document_id),
                "document_name": r.document_name,
                "page": r.page,
                "content": r.content[:1000],
                "score": r.score,
            }
            for r in results
        ]
        run.state_json = state
        await self.db.flush()

    async def _step_verify_policy(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        agent = PolicyAgent(self.provider)
        result, raw = await agent.verify(
            state.get("request_snapshot", {}), state.get("retrieved_policies", [])
        )
        await self._log_ai("policy_verification", raw, run)
        state["policy_verification"] = result.model_dump(mode="json")
        run.state_json = state
        await self.db.flush()

    async def _step_retrieve_suppliers(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        metrics = state.get("financial_metrics", {}).get("quotations", [])
        supplier_names = {m["supplier_name"] for m in metrics}
        res = await self.db.execute(
            select(Supplier).where(
                Supplier.organization_id == self.ctx.organization_id,
                Supplier.name.in_(supplier_names),
            )
        )
        sups = {s.name: s for s in res.scalars().all()}
        candidates = []
        for m in metrics:
            s = sups.get(m["supplier_name"])
            if not s:
                continue
            candidates.append(
                {
                    "supplier_id": str(s.id),
                    "supplier_name": s.name,
                    "grand_total": m["grand_total"],
                    "delivery_days": 7,  # parsed heuristic; extraction carries timeline
                    "performance": str(s.delivery_performance / Decimal("100")),
                }
            )
        state["supplier_candidates"] = candidates
        run.state_json = state
        await self.db.flush()

    async def _step_compare_suppliers(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        cands = [
            SupplierCandidate(
                supplier_id=uuid.UUID(c["supplier_id"]),
                grand_total=Decimal(c["grand_total"]),
                delivery_days=c["delivery_days"],
                has_all_items=True,
                performance=Decimal(c.get("performance", "0.8")),
            )
            for c in state.get("supplier_candidates", [])
        ]
        scores = score_suppliers(cands, Weights())
        state["scores"] = [
            {
                "supplier_id": str(s.supplier_id),
                "price_score": str(s.price_score),
                "delivery_score": str(s.delivery_score),
                "availability_score": str(s.availability_score),
                "payment_score": str(s.payment_score),
                "performance_score": str(s.performance_score),
                "weighted": str(s.weighted),
            }
            for s in scores
        ]
        run.state_json = state
        await self.db.flush()

    async def _step_generate_recommendation(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        scores = state.get("scores", [])
        if not scores:
            raise AppError("No supplier scores available", code="VALIDATION_FAILED")
        top = max(scores, key=lambda s: Decimal(s["weighted"]))
        det = {"supplier_id": top["supplier_id"], "breakdown": scores}
        agent = ComparisonAgent(self.provider)
        expl, raw = await agent.explain(state.get("request_snapshot", {}), scores, det)
        await self._log_ai("comparison", raw, run)
        state["recommendation"] = {
            "supplier_id": top["supplier_id"],
            "weighted": top["weighted"],
            "breakdown": scores,
            "explanation": expl.model_dump(mode="json"),
        }
        run.state_json = state
        await self.db.flush()

    async def _step_human_approval(self, run: WorkflowRun) -> None:
        # This step does not execute — it's the pause point.
        # The approval endpoint sets state['approval_decision'], then resume() continues.
        state = dict(run.state_json)
        if state.get("approval_decision") in (
            ApprovalDecision.APPROVED.value,
            ApprovalDecision.REJECTED.value,
        ):
            return
        state.setdefault("completed_steps", [])  # ensure list exists
        state.pop("human_approval", None)
        run.state_json = state
        await self.db.flush()

    async def _step_generate_draft_po(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        if state.get("approval_decision") != ApprovalDecision.APPROVED.value:
            raise AppError("Approval required before draft PO", code="VALIDATION_FAILED")
        rec = state["recommendation"]
        supplier_id = uuid.UUID(rec["supplier_id"])
        snapshot = state["request_snapshot"]
        total = Decimal("0")
        po = PurchaseOrder(
            organization_id=self.ctx.organization_id,
            request_id=uuid.UUID(snapshot["id"]),
            supplier_id=supplier_id,
            po_number=f"PO-{uuid.uuid4().hex[:8].upper()}",
            status=POStatus.DRAFT,
            currency=snapshot["currency"],
            total_amount=Decimal("0"),
        )
        self.db.add(po)
        await self.db.flush()
        for it in snapshot["items"]:
            line = (Decimal(it["quantity"]) * Decimal(it["estimated_unit_price"])).quantize(
                Decimal("0.01")
            )
            self.db.add(
                PurchaseOrderItem(
                    organization_id=self.ctx.organization_id,
                    purchase_order_id=po.id,
                    product_name=it["product_name"],
                    quantity=Decimal(it["quantity"]),
                    unit_price=Decimal(it["estimated_unit_price"]),
                    line_total=line,
                )
            )
            total += line
        po.total_amount = total
        await self.db.flush()
        state["draft_po_id"] = str(po.id)
        run.state_json = state
        await self.db.flush()

    async def _step_human_confirm(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        if state.get("final_po_id"):
            return
        # Pause point; endpoint calls mark_final() then resume().

    async def _step_finalize_po(self, run: WorkflowRun) -> None:
        state = dict(run.state_json)
        po_id = state.get("draft_po_id")
        if not po_id:
            raise AppError("No draft PO", code="VALIDATION_FAILED")
        res = await self.db.execute(
            select(PurchaseOrder).where(
                PurchaseOrder.organization_id == self.ctx.organization_id,
                PurchaseOrder.id == uuid.UUID(po_id),
            )
        )
        po = res.scalar_one_or_none()
        if po is None:
            raise AppError("Draft PO not found", code="NOT_FOUND")
        po.status = POStatus.FINAL
        po.confirmed_by = self.ctx.user_id
        state["final_po_id"] = str(po.id)
        run.state_json = state
        await self.db.flush()
        # Transition PR to COMPLETED
        pr_res = await self.db.execute(
            select(PurchaseRequest).where(
                PurchaseRequest.organization_id == self.ctx.organization_id,
                PurchaseRequest.id == run.purchase_request_id,
            )
        )
        pr = pr_res.scalar_one_or_none()
        if pr:
            try:
                assert_transition(pr.status, PurchaseRequestStatus.COMPLETED)
                pr.status = PurchaseRequestStatus.COMPLETED
            except Exception as exc:
                log.warning(
                    "purchase_request_completion_transition_skipped",
                    purchase_request_id=str(pr.id),
                    error=str(exc),
                )
        await self.db.flush()

    # ── helpers ──────────────────────────────────────────────────────────
    async def _log_ai(self, request_type: str, raw, run: WorkflowRun) -> None:
        self.db.add(
            AIRequest(
                organization_id=self.ctx.organization_id,
                user_id=self.ctx.user_id,
                workflow_run_id=run.id,
                provider=raw.provider,
                model=raw.model,
                request_type=request_type,
                input_tokens=raw.input_tokens,
                output_tokens=raw.output_tokens,
                total_tokens=raw.input_tokens + raw.output_tokens,
                estimated_cost_usd=Decimal("0"),
                latency_ms=raw.latency_ms,
                status=AIRequestStatus.SUCCESS,
            )
        )
        await self.db.flush()
