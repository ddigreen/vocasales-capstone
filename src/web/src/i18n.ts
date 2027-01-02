// Interface language. The choice is kept in the browser; the first time it follows the browser's language.

import { useSyncExternalStore } from "react";
import { ERRORS_RU, NOUNS, RU } from "./ru";

export type Lang = "en" | "ru";
export type Text = keyof typeof RU;

const KEY = "vocasales.language";
const listeners = new Set<() => void>();

function first(): Lang {
  const saved = localStorage.getItem(KEY);
  if (saved === "en" || saved === "ru") return saved;
  return navigator.language.startsWith("ru") ? "ru" : "en";
}

let current = first();
document.documentElement.lang = current;

export const lang = () => current;

export function setLang(next: Lang) {
  current = next;
  localStorage.setItem(KEY, next);
  document.documentElement.lang = next;
  listeners.forEach((update) => update());
}

/** Used once, in App: the whole page is drawn again when the language changes. */
export function useLang(): Lang {
  return useSyncExternalStore((update) => {
    listeners.add(update);
    return () => listeners.delete(update);
  }, lang);
}

const fill = (text: string, values: Record<string, string | number>) => text.replace(/\{(\w+)\}/g, (_, name: string) => String(values[name] ?? ""));

export function t(text: Text, values: Record<string, string | number> = {}): string {
  return fill(current === "ru" ? RU[text] : text.split("#")[0]!, values);
}

const RULES = new Intl.PluralRules("ru");

/** A number with its word: 1 call, 2 calls; 1 звонок, 2 звонка, 5 звонков. */
export function count(n: number, noun: keyof typeof NOUNS): string {
  const { en, ru } = NOUNS[noun];
  if (current === "en") return `${n} ${n === 1 ? en[0] : en[1]}`;
  const form = RULES.select(n);
  return `${n} ${form === "one" ? ru[0] : form === "few" ? ru[1] : ru[2]}`;
}

/** A message of the API Service in the chosen language. */
export function errorText(code: string, message: string): string {
  const text = current === "ru" ? ERRORS_RU[code] : undefined;
  return text ? fill(text, { n: message.match(/\d+(?=\D*$)/)?.[0] ?? "" }) : message;
}
