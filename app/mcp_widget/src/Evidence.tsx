import { useEffect, useMemo, useState } from "react";
import type { Finding, FindingKind, Review } from "./types";
import { payload, useHost } from "./ui";

const KIND_LABEL: Record<FindingKind, string> = {
  hidden: "Hidden text", instruction: "Suspicious text", account: "Account", bank: "Bank code", amount: "Amount",
};

/** The invoice itself, closed until asked for. The findings are boxed on the page so nothing is taken on trust. */
export function Evidence({ invoiceId, proposalId }: { invoiceId: string; proposalId?: string }) {
  const app = useHost();
  const [open, setOpen] = useState(false);
  const [review, setReview] = useState<Review | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [images, setImages] = useState<Record<number, string>>({});
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState(0);

  useEffect(() => {
    if (!open || review) return;
    let live = true;
    app.callServerTool({ name: "get_invoice_review", arguments: { invoice_id: invoiceId, ...(proposalId ? { proposal_id: proposalId } : {}) } })
      .then((result) => {
        const data = payload(result) as Review | undefined;
        if (!live) return;
        if (!data || result.isError) throw new Error("The invoice could not be loaded.");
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
  const onPage = useMemo(
    () => findings.map((finding, index) => ({ finding, index })).filter(({ finding }) => finding.box && finding.page === page),
    [findings, page],
  );
  const choose = (index: number) => {
    setSelected(index);
    const target: Finding | undefined = findings[index];
    if (target?.page) setPage(target.page);
  };

  if (!open) {
    return <button className="btn small link" onClick={() => setOpen(true)}>View invoice</button>;
  }
  return (
    <section className="evidence" aria-label="Invoice">
      <button className="btn small link" onClick={() => setOpen(false)}>Hide invoice</button>
      {error && <div className="notice bad">{error}</div>}
      {!review && !error && <div className="skeleton" aria-busy />}
      {review && (
        <>
          {findings.length > 0 && (
            <div className="chips" role="group" aria-label="Findings">
              {findings.map((finding, index) => (
                <button key={index} className={`chip k-${finding.kind}`} aria-pressed={index === selected} onClick={() => choose(index)}>
                  <i />{KIND_LABEL[finding.kind]}
                </button>
              ))}
            </div>
          )}
          {review.page_count > 0 ? (
            <div className="page">
              {images[page] ? <img src={images[page]} alt={`Invoice page ${page}`} /> : <div className="skeleton" style={{ height: 360 }} />}
              {onPage.map(({ finding, index }) => (
                <span key={index} className={`mark ${finding.kind} k-${finding.kind} ${index === selected ? "on" : ""}`} aria-hidden
                  style={{ left: `${finding.box![0] * 100}%`, top: `${finding.box![1] * 100}%`, width: `${finding.box![2] * 100}%`, height: `${finding.box![3] * 100}%` }} />
              ))}
            </div>
          ) : (
            <p className="muted small">{review.preview_unavailable ? "The invoice preview is not available." : "No PDF is stored for this invoice."}</p>
          )}
          {review.page_count > 1 && (
            <div className="pager">
              <button className="btn small ghost" disabled={page <= 1} onClick={() => setPage(page - 1)} aria-label="Previous page">←</button>
              <span className="muted small">Page {page} of {review.page_count}</span>
              <button className="btn small ghost" disabled={page >= review.page_count} onClick={() => setPage(page + 1)} aria-label="Next page">→</button>
            </div>
          )}
        </>
      )}
    </section>
  );
}
