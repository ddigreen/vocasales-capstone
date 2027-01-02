import { AudioLines, ChevronRight, ListChecks, Search, Text as TextIcon, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { CallRow, SystemStatus } from "../api";
import { around, clock, LANGUAGE, moment, type Period, periodDays, PERIODS } from "../format";
import { useData } from "../hooks";
import { count, type Text, t } from "../i18n";
import { FindingChip, Notice, OutcomeTag } from "../parts/Bits";
import { MiniWave } from "../parts/MiniWave";
import type { UploadStart } from "../parts/UploadDialog";

type Tab = "all" | "review" | "active";
const TABS: Record<Tab, Text> = { all: "All", review: "To review", active: "In progress" };
const isActive = (c: CallRow) => c.status === "queued" || c.status === "processing";

interface Props {
  system: SystemStatus | null;
  startWords: string;
  startTab: Tab;
  /** Opens the upload form. Null when this role cannot upload. */
  onUpload: ((start: UploadStart) => void) | null;
}

export function Calls({ system, startWords, startTab, onUpload }: Props) {
  const [words, setWords] = useState(startWords);
  const [applied, setApplied] = useState(startWords);
  const [language, setLanguage] = useState("");
  const [period, setPeriod] = useState<Period>("all");
  const [tab, setTab] = useState<Tab>(startTab);

  useEffect(() => {
    const timer = window.setTimeout(() => setApplied(words.trim()), 250);
    return () => window.clearTimeout(timer);
  }, [words]);

  const query = new URLSearchParams(Object.entries({ q: applied, language, ...periodDays(period) }).filter(([, v]) => v)).toString();
  const { data: calls, error, reload } = useData<CallRow[]>(`/calls?${query}`, (rows) => (rows.some(isActive) ? 1000 : 5000));

  const groups: Record<Tab, CallRow[]> = {
    all: calls ?? [],
    review: (calls ?? []).filter((c) => c.drafts > 0),
    active: (calls ?? []).filter((c) => isActive(c) || c.status === "failed"),
  };
  const shown = groups[tab];
  const firstDraft = shown.find((c) => c.drafts > 0);

  return (
    <>
      <div className="title-row">
        <h1>{t("Calls")}</h1>
      </div>
      {onUpload && <UploadPanel onUpload={onUpload} />}
      {error && (
        <Notice tone="bad" action={<button onClick={reload}>{t("Try again")}</button>}>
          {error.text}
        </Notice>
      )}
      {system && !system.worker_online && (
        <Notice tone="warn">
          <strong>{t("The Speech Worker is off.")}</strong> {t("You can still upload calls. They wait in the queue until it starts.")}
        </Notice>
      )}
      <div className="toolbar">
        <div className="tabs" role="group" aria-label={t("Show calls")}>
          {(Object.keys(TABS) as Tab[]).map((key) => (
            <button key={key} aria-pressed={tab === key} onClick={() => setTab(key)}>
              {t(TABS[key])} <span>{groups[key].length}</span>
            </button>
          ))}
        </div>
        <label className="search" data-hint="search">
          <Search size={18} aria-hidden="true" />
          <input type="search" value={words} onChange={(e) => setWords(e.target.value)} placeholder={t("Words from a call or a deal ID")} aria-label={t("Search in calls")} maxLength={100} />
        </label>
        <select aria-label={t("Language")} value={language} onChange={(e) => setLanguage(e.target.value)}>
          <option value="">{t("All languages")}</option>
          {Object.entries(LANGUAGE).map(([k, v]) => (
            <option key={k} value={k}>
              {t(v)}
            </option>
          ))}
        </select>
        <select aria-label={t("Recorded")} value={period} onChange={(e) => setPeriod(e.target.value as Period)}>
          {(Object.keys(PERIODS) as Period[]).filter((p) => p !== "custom").map((p) => (
            <option key={p} value={p}>
              {t(PERIODS[p])}
            </option>
          ))}
        </select>
      </div>
      {calls && shown.length === 0 && (
        <div className="empty">
          <p>
            {t(
              query
                ? "No call matches this search."
                : tab === "review"
                  ? "Every finding is reviewed."
                  : tab === "active"
                    ? "No call is being processed."
                    : onUpload
                      ? "No calls yet. Upload the first recording above."
                      : "No calls yet. Sales representatives upload them.",
            )}
          </p>
        </div>
      )}
      {shown.length > 0 && (
        <ul className="calls">
          {shown.map((c, i) => (
            <Row key={c.call_id} call={c} words={applied} first={i === 0} firstDraft={c === firstDraft} />
          ))}
        </ul>
      )}
    </>
  );
}

/** The main action of a sales representative: one press or one drop, and what happens next. */
function UploadPanel({ onUpload }: { onUpload: (start: UploadStart) => void }) {
  const input = useRef<HTMLInputElement>(null);
  return (
    <section className="upload-panel" data-hint="upload" aria-labelledby="upload-panel-title">
      <div>
        <h2 id="upload-panel-title">{t("Upload a sales call")}</h2>
        <p>{t("Drop a recording here or choose a file. The system writes the text and finds objections and next actions.")}</p>
        <ol aria-hidden="true">
          <li>
            <AudioLines size={18} /> {t("Recording")}
          </li>
          <li>
            <TextIcon size={18} /> {t("Transcript")}
          </li>
          <li>
            <ListChecks size={18} /> {t("Findings")}
          </li>
        </ol>
      </div>
      <div className="upload-panel-action">
        <button onClick={() => input.current!.click()}>
          <Upload size={26} aria-hidden="true" /> {t("Choose a recording")}
        </button>
        <small>{t("WAV or MP3, up to 50 MB and 30 minutes")}</small>
        <input
          ref={input}
          type="file"
          accept=".wav,.mp3,audio/wav,audio/mpeg"
          className="visually-hidden"
          tabIndex={-1}
          aria-hidden="true"
          onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (file) onUpload({ file });
          }}
        />
      </div>
    </section>
  );
}

function Row({ call: c, words, first, firstDraft }: { call: CallRow; words: string; first: boolean; firstDraft: boolean }) {
  const [before, match, after] = c.hit ? around(c.hit.text, words) : ["", "", ""];
  return (
    <li data-hint={first ? "call" : undefined}>
      <a href={`#/calls/${c.call_id}${c.hit ? `?s=${c.hit.start_s}` : ""}`}>
        <span className="row-wave">
          {c.status === "completed" ? <MiniWave call={c} /> : <progress value={c.status === "processing" ? c.progress : 0} max={1} aria-label={t("Transcription progress")} />}
          <small>{clock(c.duration_s)}</small>
        </span>
        <span className="row-deal">
          <strong>{c.deal}</strong> <OutcomeTag outcome={c.outcome} />
          <small>
            {c.representative}, {moment(c.recorded_at)}
          </small>
        </span>
        <span className="row-language">{t(LANGUAGE[c.language])}</span>
        <span className="row-result" data-hint={firstDraft ? "draft" : undefined}>
          {c.status === "queued" && <span className="muted">{c.attempts > 0 ? t("In the queue, attempt {n} of 3", { n: c.attempts + 1 }) : t("In the queue")}</span>}
          {c.status === "processing" && <span>{t("Transcribing, {n}%", { n: Math.round(c.progress * 100) })}</span>}
          {c.status === "failed" && <span className="bad-text">{t("Failed after {attempts}", { attempts: count(c.attempts, "attemptAfter") })}</span>}
          {c.status === "completed" && c.marks.length === 0 && <span className="muted">{t("Nothing found")}</span>}
          {c.status === "completed" && c.marks.map((m, i) => <FindingChip key={i} type={m.type} category={m.category} draft={m.status === "draft"} />)}
        </span>
        <span className="row-review">{c.drafts > 0 && t("{n} to review", { n: c.drafts })}</span>
        <ChevronRight size={18} aria-hidden="true" />
        {c.hit && (
          <q>
            <small>{clock(c.hit.start_s)}</small> {before}
            <mark>{match}</mark>
            {after}
          </q>
        )}
      </a>
    </li>
  );
}
