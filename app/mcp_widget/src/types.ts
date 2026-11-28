export type Reason = { code: string; message: string; hidden_text?: string | null };

export type PaymentState =
  | "ready" | "needs_you" | "blocked" | "paid" | "in_progress" | "rejected" | "failed" | "reconcile";

export type Payment = {
  proposal_id: string;
  kind?: "invoice";
  invoice_id?: string;
  decision: "CLEAR" | "HOLD" | "BLOCK";
  state?: PaymentState;
  owner_decision?: string | null;
  reasons: Reason[];
  payment_status?: string;
  // An invoice proposal names a supplier and an invoice. A purchase proposal names a merchant.
  review?: {
    supplier_name?: string;
    merchant_name?: string | null;
    merchant_origin?: string | null;
    invoice_no?: string;
    amount_minor: number;
    currency: string;
    masked_recipient?: string | null;
    hidden_text?: string | null;
  };
  bank_reference?: string;
  failure_code?: string;
  owner_url?: string;
  created_at?: string;
};

export type Invoice = {
  invoice_id: string;
  supplier_name: string;
  invoice_no: string;
  bank_id: string;
  masked_account: string;
  amount_minor: number;
  currency: string;
  status: string;
  has_pdf: boolean;
  has_hidden_text: boolean;
  hidden_text?: string;
  visible_text?: string;
};

export type FindingKind = "hidden" | "instruction" | "account" | "bank" | "amount";
export type Finding = { kind: FindingKind; page: number | null; text: string; box: [number, number, number, number] | null };

export type Review = {
  invoice: Invoice;
  payment: Payment | null;
  duplicate: { invoice_no: string; amount_minor: number; payment_status: string } | null;
  supplier: { name: string; masked_account: string; avg_amount_minor: number | null } | null;
  history: { invoice_no: string; amount_minor: number }[];
  preview_unavailable: boolean;
  page_count: number;
  truncated: boolean;
  findings: Finding[];
};

export type PaymentsList = {
  summary: { paid: number; ready: number; needs_you: number; blocked: number; in_progress: number; lost_minor: number };
  payments: Payment[];
  kind?: "business" | "individual";
  filter?: "all" | "pending" | "paid" | "blocked";
  total_proposals?: number;
};

export type ToolData =
  | { view: "payments"; list: PaymentsList }
  | { view: "payment"; payment: Payment }
  | { view: "invoice"; invoice: Invoice }
  | { view: "other"; value: unknown };
