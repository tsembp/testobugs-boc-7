import { useEffect, useMemo, useRef, useState } from "react";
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
  const pageRef = useRef<HTMLDivElement>(null);
  const [pageWidth, setPageWidth] = useState(0);
  const [ratio, setRatio] = useState(1.414);  // page height over width, from the image itself
  const [mode, setMode] = useState<"annotated" | "original">("original");  // open on the plain page: it looks fine until you switch
  const [pdfError, setPdfError] = useState<string | null>(null);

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

  // The page is drawn at whatever width the chat gives it. Measuring it lets the revealed text match the size it has on the page.
  useEffect(() => {
    const element = pageRef.current;
    if (!element) return;
    const observer = new ResizeObserver(() => setPageWidth(element.clientWidth));
    observer.observe(element);
    setPageWidth(element.clientWidth);
    return () => observer.disconnect();
  }, [images[page], open]);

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

  // The PDF opens in its own browser tab through a short-lived link, so it can be read at full size.
  const openPdf = async () => {
    setPdfError(null);
    const result = await app.callServerTool({ name: "get_invoice_pdf_link", arguments: { invoice_id: invoiceId } });
    const url = (payload(result) as { url?: string } | undefined)?.url;
    if (result.isError || !url) {
      setPdfError(result.content?.find((part) => part.type === "text")?.text ?? "The PDF could not be opened.");
      return;
    }
    await app.openLink({ url });
  };

  const annotated = findings.some((finding) => finding.box);
  const showMarks = mode === "annotated";

  // One row, always: the toggle (View invoice, then Hide) and Open PDF on the left, the page view on the right.
  return (
    <section className="evidence" aria-label="Invoice">
      <div className="links between">
        <span className="left">
          <button className="btn small link" onClick={() => setOpen(!open)}>{open ? "Hide" : "View invoice"}</button>
          <button className="btn small link" onClick={openPdf}>Open PDF ↗</button>
        </span>
        {open && annotated && (
          <div className="seg" role="group" aria-label="Invoice view">
            <button aria-pressed={mode === "original"} onClick={() => setMode("original")}>Original</button>
            <button aria-pressed={mode === "annotated"} onClick={() => setMode("annotated")}>Annotated</button>
          </div>
        )}
      </div>
      {pdfError && <div className="notice bad">{pdfError}</div>}
      {open && (
        <>
      {error && <div className="notice bad">{error}</div>}
      {!review && !error && <div className="skeleton" aria-busy />}
      {review && (
        <>
          {findings.length > 0 && showMarks && (
            <div className="chips" role="group" aria-label="Findings">
              {findings.map((finding, index) => ({ finding, index })).filter(({ finding, index }) => findings.findIndex((other) => other.kind === finding.kind) === index).map(({ finding, index }) => (
                <button key={index} className={`chip k-${finding.kind}`} aria-pressed={index === selected} onClick={() => choose(index)}>
                  <i />{KIND_LABEL[finding.kind]}
                </button>
              ))}
            </div>
          )}
          {review.page_count > 0 ? (
            <div className="page" ref={pageRef}>
              {images[page] ? <img src={images[page]} alt={`Invoice page ${page}`} onLoad={(e) => setRatio(e.currentTarget.naturalHeight / e.currentTarget.naturalWidth)} /> : <div className="skeleton" style={{ height: 360 }} />}
              {/* The hidden text is white on white. Annotated mode draws the same words back where they sit, in red. */}
              {showMarks && pageWidth > 0 && onPage.filter(({ finding }) => finding.text && (finding.kind === "hidden" || finding.kind === "instruction")).map(({ finding, index }) => {
                const lineHeight = finding.box![3] * pageWidth * ratio;  // the line's height on screen, in pixels
                return (
                  <span key={`text-${index}`} className="reveal" aria-hidden
                    style={{ left: `${finding.box![0] * 100}%`, top: `${finding.box![1] * 100}%`, height: lineHeight, fontSize: lineHeight }}>
                    {finding.text}
                  </span>
                );
              })}
              {showMarks && onPage.map(({ finding, index }) => (
                <span key={index} className={`mark m-${finding.kind} k-${finding.kind} ${index === selected ? "on" : ""}`} aria-hidden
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
        </>
      )}
    </section>
  );
}
