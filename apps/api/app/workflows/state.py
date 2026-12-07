from __future__ import annotations

import uuid
from typing import Any, TypedDict


class ProcurementState(TypedDict, total=False):
    workflow_run_id: str
    organization_id: str
    purchase_request_id: str
    user_id: str
    request_snapshot: dict[str, Any]
    extraction_results: list[dict[str, Any]]
    extraction_valid: bool
    financial_metrics: dict[str, Any]
    retrieved_policies: list[dict[str, Any]]
    policy_verification: dict[str, Any]
    supplier_candidates: list[dict[str, Any]]
    scores: list[dict[str, Any]]
    recommendation: dict[str, Any]
    approval_id: str | None
    approval_decision: str | None
    draft_po_id: str | None
    final_po_id: str | None
    errors: list[dict[str, Any]]
