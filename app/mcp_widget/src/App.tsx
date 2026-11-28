import { useApp } from "@modelcontextprotocol/ext-apps/react";
import { useEffect, useState } from "react";
import type { Invoice, Payment, PaymentsList, ToolData } from "./types";

type ToolDataInvoices = Extract<ToolData, { view: "invoices" }>;

/** Claude reports its theme. The view follows it, so it sits in the chat instead of on top of it. */
const applyTheme = (theme?: string) => { document.documentElement.dataset.theme = theme === "dark" ? "dark" : "light"; };
import { HostContext, Logo, payload } from "./ui";
import { InvoiceDetail, InvoicesView, PaymentCard, PaymentsView } from "./views";

/** Every Entoli tool returns a different shape. The shape says which view to draw. */
function classify(value: unknown): ToolData {
  const data = value as Record<string, unknown> | undefined;
  if (data && Array.isArray(data.invoices)) {
    return { view: "invoices", invoices: data.invoices as Invoice[], filter: data.filter as ToolDataInvoices["filter"], total: data.total_invoices as number | undefined };
  }
  if (data && Array.isArray(data.payments)) return { view: "payments", list: data as unknown as PaymentsList };
  if (data && typeof data.proposal_id === "string" && Array.isArray(data.reasons)) return { view: "payment", payment: data as unknown as Payment };
  if (data && typeof data.invoice_id === "string" && "supplier_name" in data) return { view: "invoice", invoice: data as unknown as Invoice };
  return { view: "other", value };
}

export function App() {
  const [data, setData] = useState<ToolData | null>(null);
  const { app, error } = useApp({
    appInfo: { name: "Entoli", version: "0.1.0" },
    capabilities: {},
    onAppCreated: (created) => {
      created.ontoolresult = (result) => setData(classify(payload(result)));
      created.onhostcontextchanged = (context) => { if (context.theme) applyTheme(context.theme); };
    },
  });

  useEffect(() => { if (app) applyTheme(app.getHostContext()?.theme); }, [app]);

  if (error) return <div className="sheet edge-bad">Entoli could not start: {error.message}</div>;
  if (!app || !data) {
    return <section className="sheet" aria-busy><div className="head"><Logo /></div><div className="skeleton" /></section>;
  }
  return (
    <HostContext.Provider value={app}>
      {data.view === "invoices" && <InvoicesView invoices={data.invoices} filter={data.filter} total={data.total} />}
      {data.view === "payments" && <PaymentsView list={data.list} />}
      {data.view === "payment" && <PaymentCard payment={data.payment} />}
      {data.view === "invoice" && <InvoiceDetail invoice={data.invoice} />}
      {data.view === "other" && <section className="sheet"><div className="head"><Logo /></div><p className="muted">Nothing to show for this result.</p></section>}
    </HostContext.Provider>
  );
}
