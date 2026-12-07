export type PRStatus =
  | "DRAFT" | "SUBMITTED" | "UNDER_REVIEW" | "AI_PROCESSING"
  | "PENDING_APPROVAL" | "APPROVED" | "REJECTED" | "CANCELLED" | "COMPLETED";

export interface PRItem {
  id: string;
  product_name: string;
  description: string | null;
  quantity: string;
  estimated_unit_price: string;
}

export interface PurchaseRequest {
  id: string;
  organization_id: string;
  requester_id: string;
  title: string;
  description: string;
  department: string;
  priority: string;
  expected_delivery_date: string | null;
  estimated_budget: string;
  currency: string;
  status: PRStatus;
  items: PRItem[];
}

export interface Supplier {
  id: string;
  name: string;
  contact_name: string | null;
  email: string | null;
  phone: string | null;
  rating: string;
  delivery_performance: string;
  risk_level: string;
}

export interface WorkflowRun {
  id: string;
  status: "PENDING" | "RUNNING" | "PAUSED" | "COMPLETED" | "FAILED" | "CANCELLED";
  current_step: string | null;
  state: Record<string, unknown>;
  steps: Array<{
    step_name: string;
    status: "PENDING" | "RUNNING" | "COMPLETED" | "FAILED" | "SKIPPED";
    attempt: number;
    started_at: string | null;
    completed_at: string | null;
    error: string | null;
  }>;
}

