import type { FindingStatus, Language, Outcome, Role } from "./api";
import { lang, type Text, t } from "./i18n";

// Names of stored values. They are keys of the texts: show them with t().
export const LANGUAGE: Record<Language, Text> = { ru: "Russian", kk: "Kazakh", mixed: "Mixed Russian and Kazakh" };
export const OUTCOME: Record<Outcome, Text> = { won: "Won", lost: "Lost", open: "Open" };
export const ROLE: Record<Role, Text> = {
  representative: "Sales representative",
  manager: "Sales manager",
  analyst: "Analyst",
  administrator: "Administrator",
};
const CATEGORY: Record<string, Text> = {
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
export const STATUS: Record<FindingStatus, Text> = {
  draft: "Draft",
  confirmed: "Confirmed",
  corrected: "Corrected",
  rejected: "Rejected",
};

export const label = (category: string) => (CATEGORY[category] ? t(CATEGORY[category]) : category);

export function clock(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}

export function money(amount: number, currency: string): string {
  return `${Math.round(amount).toLocaleString("en-US").replaceAll(",", "\u202f")} ${currency}`;
}

const formats = (locale: string) => ({
  day: new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", year: "numeric" }),
  moment: new Intl.DateTimeFormat(locale, { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }),
});
const FORMATS = { en: formats("en-GB"), ru: formats("ru-RU") };
export const day = (iso: string) => FORMATS[lang()].day.format(new Date(iso.length === 10 ? `${iso}T00:00` : iso));
export const moment = (iso: string) => FORMATS[lang()].moment.format(new Date(iso));

const isoDay = (d: Date) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;

export type Period = "all" | "month" | "previous" | "days90" | "custom";
export const PERIODS: Record<Period, Text> = { all: "All time", month: "This month", previous: "Last month", days90: "Last 90 days", custom: "Choose dates" };

/** First and last day of a named period, in the user's own time zone. */
export function periodDays(period: Period, today = new Date()): { from: string; to: string } {
  const [year, month, date] = [today.getFullYear(), today.getMonth(), today.getDate()];
  if (period === "month") return { from: isoDay(new Date(year, month, 1)), to: isoDay(new Date(year, month + 1, 0)) };
  if (period === "previous") return { from: isoDay(new Date(year, month - 1, 1)), to: isoDay(new Date(year, month, 0)) };
  if (period === "days90") return { from: isoDay(new Date(year, month, date - 90)), to: isoDay(today) };
  return { from: "", to: "" };
}

/** Splits a text around the first place where the search words occur. */
export function around(text: string, words: string): [string, string, string] {
  const plain = (s: string) => s.toLowerCase().replaceAll("ё", "е");
  const wanted = plain(words).split(/\s+/).filter(Boolean).join(" ");
  const i = wanted ? plain(text).indexOf(wanted) : -1;
  return i < 0 ? [text, "", ""] : [text.slice(0, i), text.slice(i, i + wanted.length), text.slice(i + wanted.length)];
}

/** One digit after the point, or after the comma in Russian. */
export const tenths = (value: number) => value.toFixed(1).replace(".", lang() === "ru" ? "," : ".");
