import {
  Ban,
  CalendarDays,
  Check,
  CircleAlert,
  CircleQuestionMark,
  Clock,
  Info,
  type LucideIcon,
  Moon,
  Pause,
  PhoneCall,
  Play,
  Puzzle,
  Send,
  Sun,
  Tag,
  TriangleAlert,
  Users,
} from "lucide-react";
import { type ReactNode, useState } from "react";
import type { Finding, Outcome } from "../api";
import { label, OUTCOME } from "../format";
import { lang, setLang, t } from "../i18n";
import { applyTheme, type Theme } from "../theme";

const ICONS: Record<string, LucideIcon> = {
  price: Tag,
  timing: Clock,
  competitor: Users,
  no_need: Ban,
  fit: Puzzle,
  send_info: Send,
  meeting: CalendarDays,
  follow_up: PhoneCall,
};

export function CategoryIcon({ category, size = 16 }: { category: string; size?: number }) {
  const Icon = ICONS[category] ?? CircleQuestionMark;
  return <Icon size={size} aria-hidden="true" />;
}

/** A finding in one small label. A draft has a dashed border, a reviewed finding is filled. */
export function FindingChip({ type, category, draft = false }: { type: Finding["type"]; category: string; draft?: boolean }) {
  return (
    <span className={`chip ${type} ${draft ? "draft" : ""}`} title={t(draft ? "Draft, not reviewed yet" : "Reviewed")}>
      <CategoryIcon category={category} size={14} /> {label(category)}
    </span>
  );
}

export function OutcomeTag({ outcome }: { outcome: Outcome }) {
  return <span className={`outcome ${outcome}`}>{t(OUTCOME[outcome])}</span>;
}

/** Initials on a colour that stays the same for the same person. */
export function Avatar({ name, large = false }: { name: string; large?: boolean }) {
  const letters = name.split(" ").map((part) => part[0]).slice(0, 2).join("");
  const tone = [...name].reduce((sum, c) => (sum * 7 + c.charCodeAt(0)) % 9973, 0) % 5;
  return (
    <span className={`avatar tone-${tone} ${large ? "large" : ""}`} aria-hidden="true">
      {letters}
    </span>
  );
}

export function Notice({ tone = "info", children, action }: { tone?: "info" | "warn" | "bad" | "good"; children: ReactNode; action?: ReactNode }) {
  const Icon = { info: Info, warn: TriangleAlert, bad: CircleAlert, good: Check }[tone];
  return (
    <div className={`notice ${tone}`} role={tone === "bad" ? "alert" : "status"}>
      <Icon size={20} aria-hidden="true" />
      <div>{children}</div>
      {action}
    </div>
  );
}

export function PlayIcon({ playing = false, size = 16 }: { playing?: boolean; size?: number }) {
  return playing ? <Pause size={size} fill="currentColor" strokeWidth={0} aria-hidden="true" /> : <Play size={size} fill="currentColor" strokeWidth={1.5} aria-hidden="true" />;
}

function ThemeSwitch() {
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === "dark");
  const next: Theme = dark ? "light" : "dark";
  const label = t(dark ? "Switch to light theme" : "Switch to dark theme");
  const Icon = dark ? Sun : Moon;

  return (
    <button
      className="theme-toggle"
      aria-label={label}
      title={label}
      onClick={() => {
        applyTheme(next, true);
        setDark(!dark);
      }}
    >
      <Icon size={19} aria-hidden="true" />
    </button>
  );
}

/** Each language is written in itself, so a person finds their own. */
export function LanguageSwitch() {
  return (
    <div className="preferences">
      <div className="languages" role="group" aria-label="Language / Язык">
        <button aria-pressed={lang() === "ru"} onClick={() => setLang("ru")} lang="ru" title="Русский">
          RU
        </button>
        <button aria-pressed={lang() === "en"} onClick={() => setLang("en")} lang="en" title="English">
          EN
        </button>
      </div>
      <ThemeSwitch />
    </div>
  );
}

export function Mark() {
  return (
    <svg viewBox="0 0 34 24" width="34" height="24" aria-hidden="true" fill="none" strokeWidth="3.4" strokeLinecap="round">
      <path stroke="currentColor" d="M3 9v6M10 5v14M24 7v10M31 10v4" />
      <path stroke="var(--coral)" d="M17 2v20" />
    </svg>
  );
}
