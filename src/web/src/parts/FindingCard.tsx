import { useState } from "react";
import { type ApiError, type Finding, request } from "../api";
import { ACTIONS, clock, day, label, OBJECTIONS } from "../format";
import { PlayIcon } from "./Bits";

interface Props {
  finding: Finding;
  canReview: boolean;
  /** Why confirming is not possible yet, or null. */
  locked: string | null;
  active: boolean;
  onPlay: () => void;
  onChanged: () => void;
}

export function FindingCard({ finding: f, canReview, locked, active, onPlay, onChanged }: Props) {
  const [editing, setEditing] = useState(false);
  const [category, setCategory] = useState(f.category);
  const [responsible, setResponsible] = useState(f.responsible ?? "");
  const [due, setDue] = useState(f.due_date ?? "");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = async (action: "confirm" | "correct" | "reject" | "reopen") => {
    setBusy(true);
    setError(null);
    try {
      await request(`/findings/${f.finding_id}`, {
        method: "PATCH",
        json: {
          action,
          expected_revision: f.revision,
          ...(action === "correct" && { category, responsible: responsible || null, due_date: due || null }),
        },
      });
      setEditing(false);
    } catch (e) {
      setError((e as ApiError).message);
    }
    setBusy(false);
    onChanged();
  };
  const draft = f.status === "draft";

  return (
    <li id={`finding-${f.finding_id}`} className={`finding ${f.type} ${f.status} ${active ? "active" : ""}`}>
      <div className="finding-head">
        <h3>{label(f.category)}</h3>
        {f.needs_recheck && <span className="chip warn">Text changed, check again</span>}
        {!draft && (
          <span className={`chip ${f.status === "rejected" ? "plain" : "good"}`}>{f.status === "rejected" ? "Rejected" : f.status === "corrected" ? "Corrected" : "Confirmed"}</span>
        )}
      </div>
      {f.quote !== null && f.start_s !== null && f.end_s !== null ? (
        <>
          <blockquote>{f.quote}</blockquote>
          <button className="listen" onClick={onPlay}>
            <PlayIcon /> Listen {clock(f.start_s)}–{clock(f.end_s)}
          </button>
        </>
      ) : (
        <p className="muted">No evidence was found in the recording, so this draft cannot be confirmed.</p>
      )}
      {f.type === "action" && (
        <dl>
          <div>
            <dt>Due</dt>
            <dd>{f.due_date ? day(f.due_date) : f.due_text ? "No exact day" : "Not stated"}{f.due_text && <span className="muted"> from “{f.due_text}”</span>}</dd>
          </div>
          <div>
            <dt>Who</dt>
            <dd>{f.responsible ? (f.responsible === "seller" ? "Seller" : "Customer") : <span className="muted">Not set</span>}</dd>
          </div>
        </dl>
      )}
      {editing ? (
        <div className="finding-edit">
          <label>
            Category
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
                Who does it
                <select value={responsible} onChange={(e) => setResponsible(e.target.value as typeof responsible)}>
                  <option value="">Not set</option>
                  <option value="seller">Seller</option>
                  <option value="customer">Customer</option>
                </select>
              </label>
              <label>
                Due date
                <input type="date" value={due} onChange={(e) => setDue(e.target.value)} />
              </label>
            </div>
          )}
          <div className="buttons">
            <button onClick={() => setEditing(false)}>Cancel</button>
            <button className="primary" disabled={busy} onClick={() => void send("correct")}>
              Save correction
            </button>
          </div>
        </div>
      ) : (
        canReview && (
          <div className="buttons">
            {draft ? (
              <>
                <button className="primary" disabled={busy || locked !== null || f.quote === null} title={locked ?? undefined} onClick={() => void send("confirm")}>
                  Confirm
                </button>
                <button disabled={busy || locked !== null || f.quote === null} title={locked ?? undefined} onClick={() => setEditing(true)}>
                  Correct
                </button>
                <button disabled={busy} onClick={() => void send("reject")}>
                  Reject
                </button>
              </>
            ) : (
              <>
                <small className="muted">by {f.reviewed_by}</small>
                <button className="quiet" disabled={busy} onClick={() => void send("reopen")}>
                  Return to draft
                </button>
              </>
            )}
          </div>
        )
      )}
      {error && <p className="bad-text" role="alert">{error}</p>}
    </li>
  );
}
