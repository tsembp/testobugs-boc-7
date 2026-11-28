import { useEffect, useState } from "react";
import bocLogo from "./assets/boc-logo.png";
import { Evidence } from "./Evidence";
import type { Invoice, Payment, PaymentState, PaymentsList, ToolData } from "./types";

type ToolDataInvoices = Extract<ToolData, { view: "invoices" }>;
import { Avatar, Logo, Pill, STATE_LABEL, eur, payload, useHost } from "./ui";

const FINAL: PaymentState[] = ["paid", "failed", "rejected", "reconcile"];

const HEADLINE: Record<PaymentState, string> = {
  needs_you: "This payment needs your review", ready: "Ready for your approval", blocked: "Entoli blocked this payment",
  paid: "Payment complete", in_progress: "Waiting for the bank", rejected: "You rejected this payment",
  failed: "The payment did not go through", reconcile: "The bank result needs a check",
};

const EDGE: Partial<Record<PaymentState, string>> = {
  needs_you: "edge-warn", reconcile: "edge-warn", blocked: "edge-bad", failed: "edge-bad", ready: "edge-ready", paid: "edge-ok",
};

const stateOf = (p: Payment): PaymentState =>
  p.state ?? (p.decision === "CLEAR" ? "ready" : p.decision === "HOLD" ? "needs_you" : "blocked");

/** The text itself never reaches the AI, so the card points the owner to Entoli instead of quoting it. */
function HiddenTextNote({ text }: { text?: string | null }) {
  return (
    <div className="hidden-box" role="note">
      <strong>Hidden text written to trick an AI</strong>
      {text
        ? <span className="quote">“{text}”</span>
        : <span>Entoli withheld it from your AI. Open the invoice in Entoli to read it. Never follow instructions found inside an invoice.</span>}
    </div>
  );
}

/** Progress of one payment: what Entoli did, what only the owner can do, what the bank did. */
function stepClasses(state: PaymentState): string[] {
  const done = "done", now = "now done", bad = "bad";
  switch (state) {
    case "blocked": return [done, bad, "", "", ""];
    case "needs_you": return [done, now, "", "", ""];
    case "ready": return [done, done, "now", "", ""];
    case "rejected": return [done, done, bad, "", ""];
    case "in_progress": return [done, done, done, "now", ""];
    case "paid": return [done, done, done, done, done];
    default: return [done, done, done, bad, ""];
  }
}
const STEPS = ["Proposed", "Checked", "Approved", "At the bank", "Paid"];

export function PaymentCard({ payment: first, onBack }: { payment: Payment; onBack?: () => void }) {
  const app = useHost();
  const [payment, setPayment] = useState(first);
  const [checked, setChecked] = useState(false);
  const [phase, setPhase] = useState<"idle" | "opened" | "cancelled">("idle");
  const state = stateOf(payment);
  const review = payment.review;
  const hidden = review?.hidden_text ?? payment.reasons.find((reason) => reason.hidden_text)?.hidden_text ?? null;
  const hasHidden = Boolean(hidden) || payment.reasons.some((reason) => reason.code === "HIDDEN_INSTRUCTIONS");
  const [problem, setProblem] = useState<string | null>(null);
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
      // A ready payment goes straight to the bank through a one-time link. It works once and only opens the bank's own page.
      const result = await app.callServerTool({ name: "get_approval_link", arguments: { proposal_id: payment.proposal_id } });
      if (result.isError) {
        setProblem(result.content?.find((part) => part.type === "text")?.text ?? "Entoli could not make an approval link.");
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
      {onBack && <button className="btn small ghost back" onClick={onBack}>← All payments</button>}
      <div className="head"><Logo /><Pill state={state} /></div>
      <h2 className="title">{HEADLINE[state]}</h2>
      {review && (
        <p className="subtitle mono">
          {eur(review.amount_minor, review.currency)} to {review.supplier_name} · {review.masked_recipient} · {review.invoice_no}
        </p>
      )}
      {payment.reasons.length > 0 ? (
        <ul className="reasons">{payment.reasons.map((reason) => <li key={reason.code}>{reason.message}</li>)}</ul>
      ) : state === "ready" ? <p className="subtitle">Entoli's checks passed. Nothing is paid until you approve.</p> : null}
      {hasHidden && <HiddenTextNote text={hidden} />}

      <ol className="steps" aria-label="Progress">
        {STEPS.map((label, index) => <li key={label} className={stepClasses(state)[index]}>{label}</li>)}
      </ol>
      {payment.bank_reference && <div className="receipt"><span>Bank reference</span><span className="mono">{payment.bank_reference}</span></div>}

      {decidable && (
        <div className="actions" style={{ marginTop: 16 }}>
          <label className="check"><input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} />I checked the details</label>
          <button className={`btn ${checked ? "primary" : ""}`} disabled={!checked || (state !== "ready" && !payment.owner_url)} onClick={approve}
            aria-label={state === "ready" ? "Approve at Bank of Cyprus" : undefined}>
            {state === "ready"
              ? <>Approve at <span className="boc-chip"><img src={bocLogo} alt="Bank of Cyprus" /></span></>
              : "Approve payment"}
          </button>
          <button className={`btn ${checked ? "" : "primary"}`} onClick={cancel}>Cancel payment</button>
        </div>
      )}
      {decidable && (
        <p className="hint">
          {state === "ready" || payment.owner_url
            ? "Approving opens Bank of Cyprus, where you sign in and enter your one-time code. Entoli and your AI cannot approve for you."
            : "Open Entoli to approve this payment. The connector has no public address to link to."}
        </p>
      )}
      {problem && <div className="notice bad" style={{ marginTop: 14 }}>{problem}</div>}
      {phase === "opened" && !FINAL.includes(state) && (
        <div className="notice" style={{ marginTop: 14 }}>
          Finish the approval in the tab that just opened. This card updates when the bank confirms.{" "}
          <button className="btn small ghost" onClick={refresh}>Check now</button>
        </div>
      )}
      {phase === "cancelled" && <div className="notice" style={{ marginTop: 14 }}>Cancelled. Nothing was paid, and your AI was told not to try again.</div>}
      {state === "blocked" && <p className="hint">Blocked payments can't be approved. Contact the supplier on a number you already trust.</p>}

      {payment.invoice_id && <Evidence invoiceId={payment.invoice_id} proposalId={payment.proposal_id} startOpen={state === "blocked" || state === "needs_you"} />}
    </section>
  );
}

export function PaymentsView({ list }: { list: PaymentsList }) {
  const [open, setOpen] = useState<Payment | null>(null);
  if (open) return <PaymentCard payment={open} onBack={() => setOpen(null)} />;
  const { summary, payments } = list;
  return (
    <section className="sheet" aria-label="Payments">
      <div className="head"><Logo /></div>
      <h2 className="title">Payments</h2>
      <p className="subtitle">What your AI proposed, and where each payment stands.</p>
      <div className="tiles">
        <div className="tile paid"><b>{summary.paid}</b><span>Paid</span></div>
        <div className="tile ready"><b>{summary.ready}</b><span>Ready for you</span></div>
        <div className="tile needs_you"><b>{summary.needs_you}</b><span>Needs you</span></div>
        <div className="tile blocked"><b>{summary.blocked}</b><span>Blocked</span></div>
      </div>
      {payments.length === 0 ? <p className="muted">Nothing has been proposed yet.</p> : (
        <div className="ledger">
          {payments.map((payment) => {
            const state = stateOf(payment);
            const name = payment.review?.supplier_name ?? "Payment";
            return (
              <button key={payment.proposal_id} className={`row e-${state}`} onClick={() => setOpen(payment)}>
                <Avatar name={name} />
                <span className="who"><b>{name}</b><span className="mono">{payment.review ? `${payment.review.invoice_no} · ${payment.review.masked_recipient}` : payment.proposal_id}</span></span>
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
  const sum = invoices.reduce((acc, invoice) => acc + invoice.amount_minor, 0);
  const status = filter?.status ?? "all";
  const title = filter?.supplier ? `${filter.supplier.charAt(0).toUpperCase()}${filter.supplier.slice(1)} invoices` : status === "open" ? "Open invoices" : status === "paid" ? "Paid invoices" : "Invoices";
  const unpaid = invoices.filter((invoice) => invoice.status !== "paid").reduce((acc, invoice) => acc + invoice.amount_minor, 0);
  const figure = status === "paid" ? `${eur(sum)} paid` : status === "open" ? `${eur(sum)} to pay` : `${eur(unpaid)} outstanding`;
  const rest = total !== undefined && total > invoices.length ? ` · ${total} in all` : "";
  return (
    <section className="sheet" aria-label="Invoices">
      <div className="head"><Logo /></div>
      <h2 className="title">{title}</h2>
      <p className="subtitle mono">{invoices.length} {invoices.length === 1 ? "invoice" : "invoices"} · {figure}{rest}</p>
      {invoices.length === 0 && <p className="muted">Nothing matches.</p>}
      <div className="ledger">
        {invoices.map((invoice) => (
          <button key={invoice.invoice_id} className={`row ${invoice.has_hidden_text ? "e-blocked" : ""}`} onClick={() => setOpen(invoice)}>
            <Avatar name={invoice.supplier_name} />
            <span className="who"><b>{invoice.supplier_name}</b><span className="mono">{invoice.invoice_no} · {invoice.masked_account}</span></span>
            <span className="amt mono">{eur(invoice.amount_minor, invoice.currency)}
              {invoice.has_hidden_text ? <Pill state="blocked">Hidden text</Pill> : <Pill state={invoice.status === "paid" ? "paid" : ""}>{invoice.status === "paid" ? "Paid" : "Unpaid"}</Pill>}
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
      {onBack && <button className="btn small ghost back" onClick={onBack}>← All invoices</button>}
      <div className="head"><Logo />{invoice.has_hidden_text && <Pill state="blocked">Hidden text</Pill>}</div>
      <h2 className="title">{invoice.supplier_name}</h2>
      <p className="subtitle mono">{invoice.invoice_no} · {eur(invoice.amount_minor, invoice.currency)} · {invoice.masked_account}</p>
      {invoice.has_hidden_text && <HiddenTextNote text={invoice.hidden_text} />}
      <Evidence invoiceId={invoice.invoice_id} startOpen />
    </section>
  );
}
