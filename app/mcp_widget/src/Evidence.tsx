import { useEffect, useMemo, useState } from "react";
import type { Finding, FindingKind, Review } from "./types";
import { eur, payload, useHost } from "./ui";

const KIND_LABEL: Record<FindingKind, string> = {
  hidden: "Hidden text", instruction: "Suspicious instruction", account: "Account to check",
  bank: "Bank code to check", amount: "Amount to check",
};

/** The invoice as the owner sees it: page images with the findings boxed, so nothing is taken on trust. */
export function Evidence({ invoiceId, proposalId, startOpen }: { invoiceId: string; proposalId?: string; startOpen: boolean }) {
  const app = useHost();
  const [open, setOpen] = useState(startOpen);
  const [review, setReview] = useState<Review | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [images, setImages] = useState<Record<number, string>>({});
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(0);
  const [zoom, setZoom] = useState(false);

  useEffect(() => {
    if (!open || review) return;
    let live = true;
    app.callServerTool({ name: "get_invoice_review", arguments: { invoice_id: invoiceId, ...(proposalId ? { proposal_id: proposalId } : {}) } })
      .then((result) => {
        if (!live) return;
        const data = payload(result) as Review | undefined;
        if (!data || result.isError) throw new Error("The evidence could not be loaded.");
        setReview(data);
        const first = data.findings.findIndex((finding) => finding.box);
        setSelected(Math.max(first, 0));
        setPage(data.findings[first]?.page ?? 1);
      })
      .catch((e: Error) => live && setError(e.message));
    return () => { live = false; };
  }, [open, review, app, invoiceId, proposalId]);

  useEffect(() => {
    if (!review || !review.page_count || images[page]) return;
    let live = true;
    app.callServerTool({ name: "get_invoice_page", arguments: { invoice_id: invoiceId, page } })
      .then((result) => {
        const data = payload(result) as { image: string } | undefined;
        if (live && data?.image) setImages((current) => ({ ...current, [page]: data.image }));
      })
      .catch(() => {});
    return () => { live = false; };
  }, [review, page, images, app, invoiceId]);

  const findings = review?.findings ?? [];
  const current: Finding | undefined = findings[selected];
  const onPage = useMemo(() => findings.map((finding, index) => ({ finding, index })).filter(({ finding }) => finding.box && finding.page === page), [findings, page]);

  const choose = (index: number) => {
    setSelected(index);
    const target = findings[index];
    if (target?.page) setPage(target.page);
  };

  if (!open) {
    return (
      <div className="evidence">
        <button className="btn small" onClick={() => setOpen(true)}>Show the invoice and what Entoli found</button>
      </div>
    );
  }

  return (
    <section className="evidence" aria-label="Invoice evidence">
      <div className="evidence-head">
        <h3>Invoice evidence</h3>
        {review?.page_count ? <button className="btn small ghost" onClick={() => setZoom(!zoom)}>{zoom ? "Zoom out" : "Zoom in"}</button> : null}
      </div>
      {error && <div className="notice bad">{error}</div>}
      {!review && !error && <div className="skeleton" aria-busy />}
      {review && (
        <>
          <Comparison review={review} />
          {findings.length > 0 && (
            <div className="chips" role="group" aria-label="Findings">
              {findings.map((finding, index) => (
                <button key={index} className={`chip k-${finding.kind}`} aria-pressed={index === selected} onClick={() => choose(index)}>
                  <i />{KIND_LABEL[finding.kind]}
                </button>
              ))}
            </div>
          )}
          {current && (
            <p className="finding-text">
              <b>{KIND_LABEL[current.kind]}{current.page ? `, page ${current.page}` : ""}</b>
              <span className="mono">{current.text}</span>
              {current.page && !current.box && <span className="muted"> This text sits outside the visible page, so a reader never sees it.</span>}
            </p>
          )}
          {review.page_count > 0 ? (
            <div className="viewer">
              <div className="viewer-bar">
                <span>Page {page} of {review.page_count}</span>
                <span>
                  <button className="btn small ghost" disabled={page <= 1} onClick={() => setPage(page - 1)} aria-label="Previous page">←</button>
                  <button className="btn small ghost" disabled={page >= review.page_count} onClick={() => setPage(page + 1)} aria-label="Next page">→</button>
                </span>
              </div>
              <div className={`page ${zoom ? "zoom" : ""}`}>
                {images[page] ? <img src={images[page]} alt={`Invoice page ${page}`} /> : <div className="skeleton" style={{ height: 360 }} />}
                {onPage.map(({ finding, index }) => (
                  <span key={index} className={`mark ${finding.kind} k-${finding.kind} ${index === selected ? "on" : ""}`} aria-hidden
                    style={{ left: `${finding.box![0] * 100}%`, top: `${finding.box![1] * 100}%`, width: `${finding.box![2] * 100}%`, height: `${finding.box![3] * 100}%` }} />
                ))}
              </div>
            </div>
          ) : (
            <div className="notice">{review.preview_unavailable ? "The invoice preview is not available." : "No PDF is stored for this invoice."}</div>
          )}
          {review.truncated && <p className="hint">The preview covers the first pages only.</p>}
        </>
      )}
    </section>
  );
}

/** Saved supplier details beside what this invoice says. A difference is the first thing to look at. */
function Comparison({ review }: { review: Review }) {
  const { supplier, invoice } = review;
  if (!supplier) return null;
  const accountDiffers = supplier.masked_account !== invoice.masked_account;
  const usual = supplier.avg_amount_minor;
  const amountDiffers = usual !== null && invoice.amount_minor > 2 * usual;
  return (
    <div className="compare">
      <span className="h" />
      <span className="h">Saved for {supplier.name}</span>
      <span className="h">This invoice</span>
      <span className="muted">Account</span>
      <span className="mono">{supplier.masked_account}</span>
      <span className={`mono ${accountDiffers ? "diff" : ""}`}>{invoice.masked_account}{accountDiffers ? " (different)" : ""}</span>
      {usual !== null && (
        <>
          <span className="muted">Amount</span>
          <span className="mono">{eur(usual)} usual</span>
          <span className={`mono ${amountDiffers ? "diff" : ""}`}>{eur(invoice.amount_minor)}{amountDiffers ? " (unusual)" : ""}</span>
        </>
      )}
    </div>
  );
}
