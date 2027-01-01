import { useState } from "react";
import type { CallRow, Me, SystemStatus } from "../api";
import { clock, LANGUAGE, moment, plural } from "../format";
import { go, useData } from "../hooks";
import { Notice, OutcomeTag } from "../parts/Bits";
import { UploadDialog } from "../parts/UploadDialog";

type Filter = "all" | "review" | "active";
const isActive = (c: CallRow) => c.status === "queued" || c.status === "processing";

export function Calls({ me }: { me: Me }) {
  const { data: calls, error, reload } = useData<CallRow[]>("/calls", (rows) => (rows.some(isActive) ? 1000 : 5000));
  const { data: system } = useData<SystemStatus>("/system", () => 4000);
  const [filter, setFilter] = useState<Filter>("all");
  const [uploading, setUploading] = useState(false);
  const canUpload = me.permissions.includes("calls.upload");

  const groups: Record<Filter, CallRow[]> = {
    all: calls ?? [],
    review: (calls ?? []).filter((c) => c.drafts > 0),
    active: (calls ?? []).filter((c) => isActive(c) || c.status === "failed"),
  };
  const shown = groups[filter];

  return (
    <>
      <div className="title-row">
        <h1>Calls</h1>
        {canUpload && (
          <button className="primary" onClick={() => setUploading(true)}>
            Upload a call
          </button>
        )}
      </div>
      {error && <Notice tone="bad" action={<button onClick={reload}>Try again</button>}>{error.message}</Notice>}
      {system && !system.worker_online && (
        <Notice tone="warn">
          <strong>The Speech Worker is not running.</strong> You can still upload calls. They wait in the queue and are
          processed when the worker starts.
        </Notice>
      )}
      <div className="tabs" role="group" aria-label="Filter calls">
        {(
          [
            ["all", "All"],
            ["review", "Waiting for review"],
            ["active", "In the queue or failed"],
          ] as const
        ).map(([key, text]) => (
          <button key={key} aria-pressed={filter === key} onClick={() => setFilter(key)}>
            {text} <span>{groups[key].length}</span>
          </button>
        ))}
      </div>
      {calls && shown.length === 0 && (
        <p className="empty">
          {filter === "all"
            ? canUpload
              ? "No calls yet. Upload a WAV or MP3 recording to start."
              : "No calls yet. Sales representatives upload them."
            : "Nothing here."}
        </p>
      )}
      {shown.length > 0 && (
        <div className="table-wrap">
          <table className="list">
            <thead>
              <tr>
                <th>Deal</th>
                <th>Recorded</th>
                <th>Representative</th>
                <th>Language</th>
                <th className="num">Length</th>
                <th>Result</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((c) => (
                <tr key={c.call_id} onClick={() => go(`/calls/${c.call_id}`)}>
                  <td>
                    <a href={`#/calls/${c.call_id}`} onClick={(e) => e.stopPropagation()}>
                      {c.deal}
                    </a>{" "}
                    <OutcomeTag outcome={c.outcome} />
                  </td>
                  <td>{moment(c.recorded_at)}</td>
                  <td>{c.representative}</td>
                  <td>{LANGUAGE[c.language]}</td>
                  <td className="num">{clock(c.duration_s)}</td>
                  <td>
                    <Result call={c} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {uploading && <UploadDialog onClose={() => setUploading(false)} onDone={(id) => go(`/calls/${id}`)} />}
    </>
  );
}

function Result({ call }: { call: CallRow }) {
  if (call.status === "queued") return <span className="muted">In the queue{call.attempts > 0 && `, attempt ${call.attempts + 1} of 3`}</span>;
  if (call.status === "processing") {
    return (
      <span className="progress-cell">
        <progress value={call.progress} max={1} aria-label="Transcription progress" /> {Math.round(call.progress * 100)}%
      </span>
    );
  }
  if (call.status === "failed") return <span className="bad-text">Failed after {plural(call.attempts, "attempt")}</span>;
  return (
    <span className="counts">
      {call.objections > 0 && (
        <span>
          <i className="dot objection" /> {plural(call.objections, "objection")}
        </span>
      )}
      {call.actions > 0 && (
        <span>
          <i className="dot action" /> {plural(call.actions, "next action")}
        </span>
      )}
      {call.objections + call.actions === 0 && <span className="muted">Nothing found</span>}
      {call.drafts > 0 && <span className="chip warn">{call.drafts} to review</span>}
    </span>
  );
}
