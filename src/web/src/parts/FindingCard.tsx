import { Check, Pencil, RotateCcw, X } from "lucide-react";
import { useState } from "react";
import { type ApiError, type Finding, request } from "../api";
import { ACTIONS, clock, day, label, OBJECTIONS, STATUS } from "../format";
import { t } from "../i18n";
import { CategoryIcon, PlayIcon } from "./Bits";

interface Props {
  finding: Finding;
  canReview: boolean;
  /** Why confirming is not possible yet, or null. */
  locked: string | null;
  active: boolean;
  /** The first card of the page carries the hint. */
  first: boolean;
  onPlay: () => void;
  onChanged: () => void;
}

export function FindingCard({ finding: f, canReview, locked, active, first, onPlay, onChanged }: Props) {
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = async (action: "confirm" | "correct" | "reject" | "reopen", changes: object = {}) => {
    setBusy(true);
    setError(null);
    try {
      await request(`/findings/${f.finding_id}`, { method: "PATCH", json: { action, expected_revision: f.revision, ...changes } });
      setEditing(false);
    } catch (e) {
      setError((e as ApiError).text);
    }
    setBusy(false);
    onChanged();
  };
  const draft = f.status === "draft";
  const blocked = busy || locked !== null || f.quote === null;

  return (
    <li id={`finding-${f.finding_id}`} data-hint={first ? "finding" : undefined} className={`finding ${f.type} ${f.status} ${active ? "active" : ""}`}>
      <div className="finding-head">
        <span className="badge">
          <CategoryIcon category={f.category} size={18} />
        </span>
        <h3>{label(f.category)}</h3>
        {f.needs_recheck && draft && <span className="state warn">{t("Text changed")}</span>}
        {!draft && (
          <span className={`state ${f.status === "rejected" ? "plain" : "good"}`}>
            {f.status === "rejected" ? <X size={14} aria-hidden="true" /> : <Check size={14} aria-hidden="true" />}
            {t(STATUS[f.status])}
          </span>
        )}
      </div>
      {f.quote !== null && f.start_s !== null && f.end_s !== null ? (
        <>
          <blockquote>{f.quote}</blockquote>
          <button className="listen" onClick={onPlay}>
            <PlayIcon size={13} /> {t("Listen {from}–{to}", { from: clock(f.start_s), to: clock(f.end_s) })}
          </button>
        </>
      ) : (
        <p className="muted">{t("No evidence was found in the recording, so this draft cannot be confirmed.")}</p>
      )}
      {f.type === "action" && !editing && (
        <dl>
          <div>
            <dt>{t("Due")}</dt>
            <dd>
              {f.due_date ? day(f.due_date) : t(f.due_text ? "No exact day" : "Not stated")}
              {f.due_text && <small> {t("from “{words}”", { words: f.due_text })}</small>}
            </dd>
          </div>
          <div>
            <dt>{t("Who")}</dt>
            <dd>{t(f.responsible === null ? "Not set" : f.responsible === "seller" ? "Seller" : "Customer")}</dd>
          </div>
        </dl>
      )}
      {editing && <Correction finding={f} busy={busy} onCancel={() => setEditing(false)} onSave={(changes) => void send("correct", changes)} />}
      {!editing && canReview && draft && (
        <div className="buttons">
          <button className="primary" disabled={blocked} title={locked ?? undefined} onClick={() => void send("confirm")}>
            <Check size={16} aria-hidden="true" /> {t("Confirm")}
          </button>
          <button disabled={blocked} title={locked ?? undefined} onClick={() => setEditing(true)}>
            <Pencil size={15} aria-hidden="true" /> {t("Correct")}
          </button>
          <button disabled={busy} onClick={() => void send("reject")}>
            <X size={16} aria-hidden="true" /> {t("Reject")}
          </button>
        </div>
      )}
      {!editing && !draft && (
        <div className="reviewed">
          <small>{f.reviewed_by}</small>
          {canReview && (
            <button className="quiet" disabled={busy} onClick={() => void send("reopen")}>
              <RotateCcw size={14} aria-hidden="true" /> {t("Return to draft")}
            </button>
          )}
        </div>
      )}
      {error && (
        <p className="bad-text" role="alert">
          {error}
        </p>
      )}
    </li>
  );
}

function Correction({ finding: f, busy, onCancel, onSave }: { finding: Finding; busy: boolean; onCancel: () => void; onSave: (changes: object) => void }) {
  const [category, setCategory] = useState(f.category);
  const [responsible, setResponsible] = useState<string>(f.responsible ?? "");
  const [due, setDue] = useState(f.due_date ?? "");
  return (
    <div className="finding-edit">
      <label>
        {t("Category")}
        <select value={category} onChange={(e) => setCategory(e.target.value)}>
          {(f.type === "objection" ? OBJECTIONS : ACTIONS).map((c) => (
            <option key={c} value={c}>
              {label(c)}
            </option>
          ))}
        </select>
      </label>
      {f.type === "action" && (
        <div className="two">
          <label>
            {t("Who does it")}
            <select value={responsible} onChange={(e) => setResponsible(e.target.value)}>
              <option value="">{t("Not set")}</option>
              <option value="seller">{t("Seller")}</option>
              <option value="customer">{t("Customer")}</option>
            </select>
          </label>
          <label>
            {t("Due date")}
            <input type="date" value={due} onChange={(e) => setDue(e.target.value)} />
          </label>
        </div>
      )}
      <div className="buttons">
        <button className="primary" disabled={busy} onClick={() => onSave({ category, responsible: responsible || null, due_date: due || null })}>
          {t("Save correction")}
        </button>
        <button onClick={onCancel}>{t("Cancel")}</button>
      </div>
    </div>
  );
}
