import { useEffect, useState } from "react";
import bocLogo from "./assets/boc-logo.png";
import { Evidence } from "./Evidence";
import type { Invoice, Payment, PaymentState, PaymentsList, ToolData } from "./types";
import { Logo, Pill, STATE_LABEL, eur, payload, useHost } from "./ui";

type ToolDataInvoices = Extract<ToolData, { view: "invoices" }>;

const FINAL: PaymentState[] = ["paid", "failed", "rejected", "reconcile"];

const HEADLINE: Record<PaymentState, string> = {
  needs_you: "Needs your review", ready: "Ready to approve", blocked: "Blocked", paid: "Paid",
  in_progress: "Waiting for the bank", rejected: "Rejected", failed: "Not paid", reconcile: "Check with the bank",
};

const EDGE: Partial<Record<PaymentState, string>> = {
  needs_you: "edge-warn", reconcile: "edge-warn", blocked: "edge-bad", failed: "edge-bad", ready: "edge-ready", paid: "edge-ok",
};

const stateOf = (p: Payment): PaymentState =>
  p.state ?? (p.decision === "CLEAR" ? "ready" : p.decision === "HOLD" ? "needs_you" : "blocked");

export function PaymentCard({ payment: first, onBack }: { payment: Payment; onBack?: () => void }) {
  const app = useHost();
  const [payment, setPayment] = useState(first);
  const [checked, setChecked] = useState(false);
  const [phase, setPhase] = useState<"idle" | "opened" | "cancelled">("idle");
  const [problem, setProblem] = useState<string | null>(null);
  const state = stateOf(payment);
  const review = payment.review;
  const decidable = (state === "ready" || state === "needs_you") && phase === "idle";

  useEffect(() => setPayment(first), [first]);

  const refresh = async () => {
    try {
      const data = payload(await app.callServerTool({ name: "get_payment_status", arguments: { proposal_id: payment.proposal_id } })) as Payment | undefined;
      if (data?.proposal_id) setPayment((current) => ({ ...current, ...data }));
    } catch { /* the next poll tries again */ }
  };

  // After the owner leaves for the bank, follow the payment until it settles.
  useEffect(() => {
    if (phase !== "opened" || FINAL.includes(state)) return;
    const timer = setInterval(refresh, 5000);
    return () => clearInterval(timer);
  });

  const approve = async () => {
    setProblem(null);
    let url = payment.owner_url;
    if (state === "ready") {
      // A ready payment goes straight to the bank through a one-time link that only opens the bank's own page.
      const result = await app.callServerTool({ name: "get_approval_link", arguments: { proposal_id: payment.proposal_id } });
      if (result.isError) {
        setProblem(result.content?.find((part) => part.type === "text")?.text ?? "Could not make an approval link.");
        return;
      }
      url = (payload(result) as { url?: string } | undefined)?.url;
    }
    if (!url) return;
    await app.openLink({ url });
    setPhase("opened");
  };
  const cancel = async () => {
    setPhase("cancelled");
    const what = review ? `${review.supplier_name} invoice ${review.invoice_no}` : "this payment";
    await app.sendMessage({ role: "user", content: [{ type: "text", text: `Cancel the payment for ${what}. Do not pay it or propose it again.` }] });
  };

  return (
    <section className={`sheet ${EDGE[state] ?? ""}`} aria-label="Payment">
      {onBack && <button className="btn small link back" onClick={onBack}>← Back</button>}
      <div className="head"><Logo /></div>
      <h2 className="title">{HEADLINE[state]}</h2>
      {review && (
        <p className="subtitle mono">{eur(review.amount_minor, review.currency)} to {review.supplier_name} · {review.invoice_no}</p>
      )}
      {payment.reasons.length > 0 && (
        <ul className="reasons">{payment.reasons.map((reason) => <li key={reason.code}>{reason.message}</li>)}</ul>
      )}
      {payment.bank_reference && <p className="receipt-line"><span>Bank reference</span> <b className="mono">{payment.bank_reference}</b></p>}

      {decidable && (
        <div className="actions">
          <label className="check"><input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} />I checked the details</label>
          <button className={`btn ${checked ? "primary" : ""}`} disabled={!checked || (state !== "ready" && !payment.owner_url)}
            onClick={approve} aria-label="Approve at Bank of Cyprus">
            Approve at <span className="boc-chip"><img src={bocLogo} alt="Bank of Cyprus" /></span>
          </button>
          <button className="btn" onClick={cancel}>Cancel</button>
        </div>
      )}
      {problem && <p className="note bad">{problem}</p>}
      {phase === "opened" && !FINAL.includes(state) && <p className="note">Finish at the bank. This updates when it's done. <button className="btn small link" onClick={refresh}>Check now</button></p>}
      {phase === "cancelled" && <p className="note">Cancelled. Nothing was paid.</p>}

      {payment.invoice_id && <Evidence invoiceId={payment.invoice_id} proposalId={payment.proposal_id} />}
    </section>
  );
}

export function PaymentsView({ list }: { list: PaymentsList }) {
  const [open, setOpen] = useState<Payment | null>(null);
  if (open) return <PaymentCard payment={open} onBack={() => setOpen(null)} />;
  const { payments } = list;
  return (
    <section className="sheet" aria-label="Payments">
      <div className="head"><Logo /></div>
      <h2 className="title">Payments</h2>
      {payments.length === 0 ? <p className="muted">Nothing has been proposed yet.</p> : (
        <div className="ledger">
          {payments.map((payment) => {
            const state = stateOf(payment);
            return (
              <button key={payment.proposal_id} className={`row e-${state}`} onClick={() => setOpen(payment)}>
                <span className="who"><b>{payment.review?.supplier_name ?? "Payment"}</b><span className="mono">{payment.review?.invoice_no ?? payment.proposal_id}</span></span>
                <span className="amt mono">{payment.review ? eur(payment.review.amount_minor, payment.review.currency) : ""}<Pill state={state}>{STATE_LABEL[state]}</Pill></span>
              </button>
            );
          })}
        </div>
      )}
    </section>
  );
}

export function InvoicesView({ invoices, filter, total }: { invoices: Invoice[]; filter?: ToolDataInvoices["filter"]; total?: number }) {
  const [open, setOpen] = useState<Invoice | null>(null);
  if (open) return <InvoiceDetail invoice={open} onBack={() => setOpen(null)} />;
  const status = filter?.status ?? "all";
  const title = filter?.supplier ? `${filter.supplier.charAt(0).toUpperCase()}${filter.supplier.slice(1)} invoices`
    : status === "open" ? "Open invoices" : status === "paid" ? "Paid invoices" : "Invoices";
  const sum = invoices.filter((invoice) => status === "paid" || invoice.status !== "paid").reduce((acc, invoice) => acc + invoice.amount_minor, 0);
  const rest = total !== undefined && total > invoices.length ? ` · ${total} in all` : "";
  return (
    <section className="sheet" aria-label="Invoices">
      <div className="head"><Logo /></div>
      <h2 className="title">{title}</h2>
      <p className="subtitle mono">{invoices.length} · {eur(sum)}{rest}</p>
      {invoices.length === 0 && <p className="muted">Nothing matches.</p>}
      <div className="ledger">
        {invoices.map((invoice) => (
          <button key={invoice.invoice_id} className={`row ${invoice.has_hidden_text ? "e-blocked" : ""}`} onClick={() => setOpen(invoice)}>
            <span className="who"><b>{invoice.supplier_name}</b><span className="mono">{invoice.invoice_no}</span></span>
            <span className="amt mono">{eur(invoice.amount_minor, invoice.currency)}
              {invoice.has_hidden_text ? <Pill state="blocked">Hidden text</Pill> : invoice.status === "paid" ? <Pill state="paid">Paid</Pill> : null}
            </span>
          </button>
        ))}
      </div>
    </section>
  );
}

export function InvoiceDetail({ invoice, onBack }: { invoice: Invoice; onBack?: () => void }) {
  return (
    <section className={`sheet ${invoice.has_hidden_text ? "edge-bad" : ""}`} aria-label="Invoice">
      {onBack && <button className="btn small link back" onClick={onBack}>← Back</button>}
      <div className="head"><Logo />{invoice.has_hidden_text && <Pill state="blocked">Hidden text</Pill>}</div>
      <h2 className="title">{invoice.supplier_name}</h2>
      <p className="subtitle mono">{invoice.invoice_no} · {eur(invoice.amount_minor, invoice.currency)}</p>
      <Evidence invoiceId={invoice.invoice_id} />
    </section>
  );
}
