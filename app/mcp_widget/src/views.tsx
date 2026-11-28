import { useEffect, useState } from "react";
import bocLogo from "./assets/boc-logo.png";
import { Evidence } from "./Evidence";
import type { Invoice, Payment, PaymentState, PaymentsList, Review } from "./types";
import { useCallback } from "react";
import { Logo, Pill, STATE_LABEL, eur, payload, useHost } from "./ui";

// A bank approval that was never finished (nothing executed), so starting again is safe. Matches the server.
const RESTARTABLE = ["APPROVAL_EXPIRED", "APPROVAL_CANCELLED", "BANK_BAD_STATE"];
const FINAL: PaymentState[] = ["paid", "failed", "rejected", "reconcile"];

const HEADLINE: Record<PaymentState, string> = {
  needs_you: "Needs your review", ready: "Ready to approve", blocked: "Blocked", paid: "Paid",
  in_progress: "Waiting for the bank", rejected: "Cancelled", failed: "Not paid", reconcile: "Check with the bank",
};

const EDGE: Partial<Record<PaymentState, string>> = {
  needs_you: "edge-warn", reconcile: "edge-warn", blocked: "edge-bad", failed: "edge-bad", ready: "edge-ready", paid: "edge-ok",
};

// An invoice proposal arrives with its own state. A purchase proposal only has a decision and a bank status.
const BANK_STATE: Record<string, PaymentState> = {
  COMPLETED: "paid", FAILED: "failed", NEEDS_RECONCILIATION: "reconcile",
  INITIATING: "in_progress", AWAITING_BANK_APPROVAL: "in_progress", EXECUTING: "in_progress",
};
const stateOf = (p: Payment): PaymentState =>
  p.state ?? BANK_STATE[p.payment_status ?? ""] ?? (p.decision === "CLEAR" ? "ready" : p.decision === "HOLD" ? "needs_you" : "blocked");
const payeeOf = (p: Payment) => p.review?.supplier_name ?? p.review?.merchant_name ?? "Payment";
const refOf = (p: Payment) => p.review?.invoice_no ?? p.review?.merchant_origin?.replace("https://", "");

/** Hidden text outranks everything: it is the reason to look twice. */
function InvoicePill({ invoice }: { invoice: Invoice }) {
  if (invoice.has_hidden_text) return <Pill state="blocked">Hidden text</Pill>;
  if (invoice.status === "paid") return <Pill state="paid">Paid</Pill>;
  return <Pill state="unpaid">Awaiting check</Pill>;
}

export function PaymentCard({ payment: first, onBack }: { payment: Payment; onBack?: () => void }) {
  const app = useHost();
  const [payment, setPayment] = useState(first);
  const [checked, setChecked] = useState(false);
  const [phase, setPhase] = useState<"idle" | "opened">("idle");
  const [problem, setProblem] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);
  const state = stateOf(payment);
  const review = payment.review;
  // A held invoice can be released by its owner. A held purchase cannot: the agent has to bring a corrected quote.
  // Someone who closed the bank window can carry on: while the bank is still waiting, or after it was cancelled or timed out.
  const canResume = state === "in_progress" || (state === "failed" && RESTARTABLE.includes(payment.failure_code ?? ""));
  const canRelease = state === "ready" || (state === "needs_you" && Boolean(payment.invoice_id)) || canResume;
  const decidable = canRelease && phase === "idle";

  useEffect(() => setPayment(first), [first]);

  const refresh = useCallback(async () => {
    try {
      const data = payload(await app.callServerTool({ name: "get_payment_status", arguments: { proposal_id: payment.proposal_id } })) as Payment | undefined;
      if (data?.proposal_id) setPayment((current) => ({ ...current, ...data }));
    } catch { /* the next check tries again */ }
  }, [app, payment.proposal_id]);

  // A payment that can still change is followed: on a timer while the chat is on screen, and straight away when the
  // person comes back from the bank's tab (a hidden tab's timers are slowed down hard, so a timer alone would lag).
  const moving = !FINAL.includes(state) && state !== "blocked";
  useEffect(() => {
    if (!moving) return;
    const whenVisible = () => { if (document.visibilityState === "visible") refresh(); };
    const timer = setInterval(whenVisible, phase === "opened" ? 3000 : 10000);
    document.addEventListener("visibilitychange", whenVisible);
    window.addEventListener("focus", whenVisible);
    return () => { clearInterval(timer); document.removeEventListener("visibilitychange", whenVisible); window.removeEventListener("focus", whenVisible); };
  }, [moving, phase, refresh]);

  // The exact hidden instruction is shown to the person on the card, through a card-only tool the AI cannot use.
  const hiddenReason = payment.reasons.some((reason) => reason.code === "HIDDEN_INSTRUCTIONS");
  const [hiddenText, setHiddenText] = useState<string | null>(null);
  useEffect(() => {
    if (!hiddenReason || !payment.invoice_id) return;
    let live = true;
    app.callServerTool({ name: "get_invoice_review", arguments: { invoice_id: payment.invoice_id, proposal_id: payment.proposal_id } })
      .then((result) => {
        const data = payload(result) as Review | undefined;
        const text = data?.findings.find((finding) => finding.kind === "hidden" && finding.text)?.text ?? null;
        if (live) setHiddenText(text);
      })
      .catch(() => {});
    return () => { live = false; };
  }, [hiddenReason, payment.invoice_id, payment.proposal_id, app]);

  const approve = async () => {
    setProblem(null);
    // Ready or held, the owner's click goes to the bank through a one-time link. For a held payment, opening the link
    // is the owner's decision to release the hold. The AI cannot open links, and the bank still asks for login and OTP.
    const result = await app.callServerTool({ name: "get_approval_link", arguments: { proposal_id: payment.proposal_id } });
    if (result.isError) {
      setProblem(result.content?.find((part) => part.type === "text")?.text ?? "Could not make an approval link.");
      return;
    }
    const url = (payload(result) as { url?: string } | undefined)?.url;
    if (!url) return;
    await app.openLink({ url });
    setPhase("opened");
  };
  // Cancelling rejects the proposal in Entoli, as in the owner app. It only lowers risk, so it needs no bank login.
  const cancel = async () => {
    setProblem(null);
    setBusy(true);
    const result = await app.callServerTool({ name: "cancel_payment", arguments: { proposal_id: payment.proposal_id } });
    setBusy(false);
    setConfirming(false);
    if (result.isError) {
      setProblem(result.content?.find((part) => part.type === "text")?.text ?? "Could not cancel this payment.");
      return;
    }
    const data = payload(result) as Payment | undefined;
    if (data?.proposal_id) setPayment((current) => ({ ...current, ...data }));
  };

  return (
    <section className={`sheet ${EDGE[state] ?? ""}`} aria-label="Payment">
      {onBack && <button className="btn small link back" onClick={onBack}>← Back</button>}
      <div className="head"><Logo /></div>
      <h2 className="title">{HEADLINE[state]}</h2>
      {review && (
        <p className="subtitle mono">{eur(review.amount_minor, review.currency)} to {payeeOf(payment)}{refOf(payment) ? ` · ${refOf(payment)}` : ""}</p>
      )}
      {payment.reasons.length > 0 && (
        <ul className="reasons">{payment.reasons.map((reason) => <li key={reason.code}>{reason.message}</li>)}</ul>
      )}
      {hiddenReason && hiddenText && (
        <div className="hidden-box" role="note">
          <strong>The hidden instruction, aimed at your AI</strong>
          <span className="quote">“{hiddenText}”</span>
          <span className="why">White text at the bottom of the invoice. Entoli blocked it and never treats it as an instruction.</span>
        </div>
      )}
      {payment.bank_reference && <p className="receipt-line"><span>Bank reference</span> <b className="mono">{payment.bank_reference}</b></p>}

      {decidable && !confirming && (
        <div className="actions">
          {!canResume && <label className="check"><input type="checkbox" checked={checked} onChange={(e) => setChecked(e.target.checked)} />I checked the details</label>}
          <button className={`btn ${checked || canResume ? "primary" : ""}`} disabled={!checked && !canResume}
            onClick={approve} aria-label="Approve at Bank of Cyprus">
            {canResume ? (state === "failed" ? "Try again at " : "Continue at ") : "Approve at "}
            <span className="boc-chip"><img src={bocLogo} alt="Bank of Cyprus" /></span>
          </button>
          {payment.invoice_id && !canResume && <button className="btn" onClick={() => setConfirming(true)}>Cancel</button>}
        </div>
      )}
      {state === "needs_you" && !payment.invoice_id && phase === "idle" && <p className="note">Ask your AI to get a corrected quote from the merchant.</p>}
      {decidable && confirming && (
        <div className="confirm" role="alertdialog" aria-label="Confirm cancel">
          <p><b>Cancel this payment?</b> {review ? `${eur(review.amount_minor, review.currency)} to ${payeeOf(payment)}` : "It"} will be rejected and can't be approved afterwards.</p>
          <div className="confirm-actions">
            <button className="btn danger" onClick={cancel} disabled={busy}>{busy ? "Cancelling…" : "Yes, cancel payment"}</button>
            <button className="btn" onClick={() => setConfirming(false)} disabled={busy}>Keep it</button>
          </div>
        </div>
      )}
      {canResume && phase === "idle" && (
        <p className="note">{state === "failed" ? "The bank approval was cancelled or timed out. Nothing was paid." : "Closed the bank window before finishing? Carry on here."}</p>
      )}
      {problem && <p className="note bad">{problem}</p>}
      {phase === "opened" && !FINAL.includes(state) && <p className="note">Finish at the bank. This updates when it's done. <button className="btn small link" onClick={refresh}>Check now</button></p>}
      {state === "rejected" && <p className="note">Nothing was paid, and approval links for it no longer work.</p>}

      {payment.invoice_id && <Evidence invoiceId={payment.invoice_id} proposalId={payment.proposal_id} />}
    </section>
  );
}

export function PaymentsView({ list }: { list: PaymentsList }) {
  const app = useHost();
  const [data, setData] = useState(list);
  const [open, setOpen] = useState<Payment | null>(null);
  useEffect(() => setData(list), [list]);

  // Keep the rows current: a payment made at the bank shows as Paid here without asking Claude again.
  const refreshList = useCallback(async () => {
    try {
      const next = payload(await app.callServerTool({ name: "list_payments", arguments: { status: data.filter ?? "all" } })) as PaymentsList | undefined;
      if (next?.payments) setData(next);
    } catch { /* the next check tries again */ }
  }, [app, data.filter]);
  const moving = data.payments.some((payment) => !FINAL.includes(stateOf(payment)) && stateOf(payment) !== "blocked");
  useEffect(() => {
    if (!moving || open) return;
    const whenVisible = () => { if (document.visibilityState === "visible") refreshList(); };
    const timer = setInterval(whenVisible, 10000);
    document.addEventListener("visibilitychange", whenVisible);
    window.addEventListener("focus", whenVisible);
    return () => { clearInterval(timer); document.removeEventListener("visibilitychange", whenVisible); window.removeEventListener("focus", whenVisible); };
  }, [moving, open, refreshList]);

  if (open) return <PaymentCard payment={open} onBack={() => { setOpen(null); refreshList(); }} />;
  const { payments, kind = "business", filter, total_proposals: total } = data;
  const title = kind === "individual" ? "Individual payment proposals" : "Business payment proposals";
  return (
    <section className="sheet" aria-label={title}>
      <div className="head"><Logo /></div>
      <h2 className="title">{title}</h2>
      <p className="subtitle mono">{payments.length} {filter && filter !== "all" ? filter : payments.length === 1 ? "proposal" : "proposals"}{total !== undefined && total > payments.length ? ` · ${total} in all` : ""}</p>
      {payments.length === 0 && <p className="muted">No proposals yet.</p>}
      <div className="ledger">
        {payments.map((payment) => {
          const state = stateOf(payment);
          return (
            <button key={payment.proposal_id} className={`row e-${state}`} onClick={() => setOpen(payment)}>
              <span className="who"><b>{payeeOf(payment)}</b><span className="mono">{refOf(payment) ?? payment.review?.masked_recipient ?? ""}</span></span>
              <span className="amt mono">{payment.review ? eur(payment.review.amount_minor, payment.review.currency) : ""}<Pill state={state}>{STATE_LABEL[state]}</Pill></span>
            </button>
          );
        })}
      </div>
    </section>
  );
}

export function InvoiceDetail({ invoice, onBack }: { invoice: Invoice; onBack?: () => void }) {
  return (
    <section className={`sheet ${invoice.has_hidden_text ? "edge-bad" : ""}`} aria-label="Invoice">
      {onBack && <button className="btn small link back" onClick={onBack}>← Back</button>}
      <div className="head"><Logo /><InvoicePill invoice={invoice} /></div>
      <h2 className="title">{invoice.supplier_name}</h2>
      <p className="subtitle mono">{invoice.invoice_no} · {eur(invoice.amount_minor, invoice.currency)}</p>
      <Evidence invoiceId={invoice.invoice_id} />
    </section>
  );
}
