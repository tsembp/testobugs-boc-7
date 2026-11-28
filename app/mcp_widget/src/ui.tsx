import { createContext, useContext } from "react";
import type { App } from "@modelcontextprotocol/ext-apps";
import wordmark from "./assets/entoli-wordmark.png";
import type { PaymentState } from "./types";

export const HostContext = createContext<App | null>(null);
export const useHost = () => useContext(HostContext)!;

export const eur = (minor: number, currency = "EUR") =>
  new Intl.NumberFormat("en-IE", { style: "currency", currency }).format(minor / 100);

/** Tool results arrive as structured content, or as JSON text for hosts that only send text. */
export function payload(result: { structuredContent?: unknown; content?: { type: string; text?: string }[] }): unknown {
  if (result.structuredContent) return result.structuredContent;
  const text = result.content?.find((part) => part.type === "text")?.text;
  try { return text ? JSON.parse(text) : undefined; } catch { return undefined; }
}

export function Logo() {
  return (
    <>
      {/* The supplied wordmark has a pale background. The owner app removes it with this same filter. */}
      <svg width="0" height="0" aria-hidden focusable="false" style={{ position: "absolute" }}>
        <filter id="entoli-wordmark-alpha" colorInterpolationFilters="sRGB">
          <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -1 0 0 0 1" />
          <feComponentTransfer result="ink-mask"><feFuncA type="linear" slope="1.4" intercept="-0.12" /></feComponentTransfer>
          <feComposite in="SourceGraphic" in2="ink-mask" operator="in" />
        </filter>
      </svg>
      <img className="wordmark" src={wordmark} alt="Entoli" />
    </>
  );
}

export const STATE_LABEL: Record<PaymentState, string> = {
  ready: "Ready to pay", needs_you: "Payment on hold", blocked: "Blocked", paid: "Paid",
  in_progress: "At the bank", rejected: "Rejected", failed: "Not paid", reconcile: "Checking with bank",
};

export function Pill({ state, children }: { state: string; children?: React.ReactNode }) {
  return <span className={`pill ${state}`}><i />{children ?? STATE_LABEL[state as PaymentState] ?? state}</span>;
}

const TINTS = ["#e9eeff:#0c1424", "#fbefd9:#8a5210", "#e4edf6:#2c5d8a", "#f3e4ee:#8a3a6b", "#eef1f8:#414d62", "#e7edf8:#35496b"];
export function Avatar({ name }: { name: string }) {
  const [bg, fg] = TINTS[[...name].reduce((sum, char) => sum + char.charCodeAt(0), 0) % TINTS.length].split(":");
  const initials = name.split(/\s+/).filter(Boolean).slice(0, 2).map((word) => word[0]).join("").toUpperCase();
  return <span className="avatar" style={{ background: bg, color: fg }}>{initials}</span>;
}
