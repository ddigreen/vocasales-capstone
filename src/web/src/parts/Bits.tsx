import type { ReactNode } from "react";
import type { Outcome } from "../api";
import { OUTCOME } from "../format";

export function OutcomeTag({ outcome }: { outcome: Outcome }) {
  return <span className={`outcome outcome-${outcome}`}>{OUTCOME[outcome]}</span>;
}

export function Notice({ tone = "info", children, action }: { tone?: "info" | "warn" | "bad"; children: ReactNode; action?: ReactNode }) {
  return (
    <div className={`notice notice-${tone}`} role={tone === "bad" ? "alert" : "status"}>
      <div>{children}</div>
      {action}
    </div>
  );
}

export function PlayIcon({ playing = false }: { playing?: boolean }) {
  return (
    <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true" fill="currentColor">
      {playing ? <path d="M4 3h3v10H4zM9 3h3v10H9z" /> : <path d="M4.5 2.6v10.8a.6.6 0 0 0 .9.5l8.6-5.4a.6.6 0 0 0 0-1L5.4 2.1a.6.6 0 0 0-.9.5z" />}
    </svg>
  );
}

export function Mark() {
  return (
    <svg viewBox="0 0 34 24" width="30" height="21" aria-hidden="true" fill="none" strokeWidth="3" strokeLinecap="round">
      <path stroke="currentColor" d="M3 9v6M10 5v14M24 7v10M31 10v4" />
      <path stroke="var(--objection)" d="M17 2v20" />
    </svg>
  );
}
