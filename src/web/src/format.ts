import type { FindingStatus, Language, Outcome, Role } from "./api";

export const LANGUAGE: Record<Language, string> = { ru: "Russian", kk: "Kazakh", mixed: "Mixed Russian and Kazakh" };
export const OUTCOME: Record<Outcome, string> = { won: "Won", lost: "Lost", open: "Open" };
export const ROLE: Record<Role, string> = {
  representative: "Sales representative",
  manager: "Sales manager",
  analyst: "Analyst",
  administrator: "Administrator",
};
export const CATEGORY: Record<string, string> = {
  price: "Price",
  timing: "Timing",
  competitor: "Competitor",
  no_need: "No need",
  fit: "Product fit",
  other: "Other",
  send_info: "Send information",
  meeting: "Meeting",
  follow_up: "Call back",
};
export const OBJECTIONS = ["price", "timing", "competitor", "no_need", "fit", "other"];
export const ACTIONS = ["send_info", "meeting", "follow_up", "other"];
export const STATUS: Record<FindingStatus, string> = {
  draft: "Draft",
  confirmed: "Confirmed",
  corrected: "Corrected",
  rejected: "Rejected",
};

export const label = (category: string) => CATEGORY[category] ?? category;

export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function money(amount: number, currency: string): string {
  return `${Math.round(amount).toLocaleString("en-US").replaceAll(",", "\u202f")} ${currency}`;
}

const DAY = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", year: "numeric" });
const MOMENT = new Intl.DateTimeFormat("en-GB", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });
export const day = (iso: string) => DAY.format(new Date(iso.length === 10 ? `${iso}T00:00` : iso));
export const moment = (iso: string) => MOMENT.format(new Date(iso));
export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
