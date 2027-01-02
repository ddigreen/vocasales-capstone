import { Check, FileUp, History, type LucideIcon, Timer, Trash2 } from "lucide-react";
import { useRef, useState } from "react";
import { type ApiError, type Records, request } from "../api";
import { clock, moment } from "../format";
import { useData } from "../hooks";
import { count, type Text, t } from "../i18n";
import { Notice } from "../parts/Bits";

const ACTION: Record<string, [Text, LucideIcon]> = {
  "deals.imported": ["Deals imported", FileUp],
  "deal.updated": ["Deal changed by an import", FileUp],
  "transcript.checked": ["Transcript checked", Check],
  "call.deletion_requested": ["Deletion requested", Trash2],
  "call.retention_expired": ["Retention period ended", Timer],
  "call.content_deleted": ["Recording and text removed", Trash2],
  "retention.changed": ["Retention period changed", Timer],
};
const PERIODS: Record<string, Text> = { "": "Until a person deletes them", "30": "30 days", "90": "90 days", "180": "180 days", "365": "1 year", "1095": "3 years" };
type Call = Records["calls"][number];

export function RecordsPage() {
  const { data, error, reload } = useData<Records>("/records", (r) => (r.calls.some((c) => c.deleted_at && !c.content_removed) ? 1000 : 10000));
  const [target, setTarget] = useState<Call | null>(null);
  const [days, setDays] = useState<string | null>(null);
  const [problem, setProblem] = useState<ApiError | null>(null);
  const deletion = useRef<HTMLDialogElement>(null);
  const retention = useRef<HTMLDialogElement>(null);

  const change = async (path: string, method: string, json?: object) => {
    setProblem(null);
    try {
      await request(path, { method, json });
    } catch (e) {
      setProblem(e as ApiError);
    }
    setDays(null);
    reload();
  };
  const firstKept = data?.calls.find((c) => !c.deleted_at);
  const names = Object.fromEntries(Object.entries(PERIODS).map(([value, text]) => [value, t(text)]));
  const saved = String(data?.retention_days ?? "");
  const chosen = days ?? saved;
  const older = (data?.calls ?? []).filter((c) => !c.deleted_at && chosen && Date.now() - new Date(c.created_at).getTime() > Number(chosen) * 86_400_000).length;
  const savePeriod = () => void change("/records/retention", "PUT", { days: chosen ? Number(chosen) : null });

  return (
    <>
      <div className="title-row">
        <h1>{t("Records")}</h1>
      </div>
      <p className="intro">{t("Delete a recording when a person withdraws consent, and set how long recordings are kept. You cannot open or hear a call with this role.")}</p>
      {(error || problem) && <Notice tone="bad">{(problem ?? error!).text}</Notice>}
      {data && (
        <div className="records">
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>{t("Deal")}</th>
                  <th>{t("Uploaded")}</th>
                  <th className="num">{t("Length")}</th>
                  <th>
                    <span className="visually-hidden">{t("Delete")}</span>
                  </th>
                </tr>
              </thead>
              <tbody>
                {data.calls.map((c) => (
                  <tr key={c.call_id} className={c.deleted_at ? "gone" : undefined}>
                    <td>
                      <strong>{c.deal}</strong> <small className="muted">{c.call_id.slice(0, 8)}</small>
                    </td>
                    <td>{moment(c.created_at)}</td>
                    <td className="num">{clock(c.duration_s)}</td>
                    <td className="end">
                      {c.deleted_at ? (
                        <span className="muted">{t(c.content_removed ? "Removed" : "Removing")}</span>
                      ) : (
                        <button
                          className="danger"
                          data-hint={c === firstKept ? "delete" : undefined}
                          onClick={() => {
                            setTarget(c);
                            deletion.current?.showModal();
                          }}
                        >
                          <Trash2 size={16} aria-hidden="true" /> {t("Delete")}
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.calls.length === 0 && <p className="empty">{t("No recordings yet.")}</p>}
          </div>
          <div className="records-side">
            <section className="panel" data-hint="retention">
              <h2>{t("Keep recordings")}</h2>
              <label>
                <span className="visually-hidden">{t("Retention period")}</span>
                <select value={chosen} onChange={(e) => setDays(e.target.value)}>
                  {Object.entries({ ...names, ...(saved && !names[saved] ? { [saved]: count(Number(saved), "day") } : {}) })
                    .sort(([a], [b]) => Number(a) - Number(b))
                    .map(([value, text]) => (
                      <option key={value} value={value}>
                        {text}
                      </option>
                    ))}
                </select>
              </label>
              <p className="muted">{t(chosen ? "Older recordings are deleted automatically with their text." : "Nothing is deleted automatically.")}</p>
              {chosen !== saved && (
                <button className="primary" onClick={() => (older > 0 ? retention.current?.showModal() : savePeriod())}>
                  {t("Save")}
                </button>
              )}
            </section>
            <section className="panel">
              <h2>{t("Log")}</h2>
              <p className="muted">{t("Who did what and when. The log never keeps the content of a call.")}</p>
              <ol className="log">
                {data.audit.map((a) => {
                  const [text, Icon] = ACTION[a.action] ?? [null, History];
                  return (
                    <li key={a.audit_id}>
                      <Icon size={16} aria-hidden="true" />
                      <span>
                        {text ? t(text) : a.action}
                        {a.entity !== "team" && a.entity_id && a.entity === "call" && ` (${a.entity_id.slice(0, 8)})`}
                        {a.entity === "deal" && ` (${a.entity_id})`}
                        <small>
                          {a.actor ?? t("Speech Worker")}, {moment(a.created_at)}
                        </small>
                      </span>
                    </li>
                  );
                })}
              </ol>
            </section>
          </div>
        </div>
      )}
      <dialog ref={deletion} aria-labelledby="delete-title">
        <h2 id="delete-title">{t("Delete the recording for deal {deal}?", { deal: target?.deal ?? "" })}</h2>
        <p>{t("The audio, every transcript version and all findings are removed. This cannot be undone.")}</p>
        <div className="buttons">
          <button onClick={() => deletion.current?.close()}>{t("Keep it")}</button>
          <button
            className="danger solid"
            onClick={() => {
              deletion.current?.close();
              void change(`/records/calls/${target!.call_id}`, "DELETE");
            }}
          >
            {t("Delete the recording")}
          </button>
        </div>
      </dialog>
      <dialog ref={retention} aria-labelledby="retention-title">
        <h2 id="retention-title">{t("Delete {recordings} now?", { recordings: count(older, "recordingObject") })}</h2>
        <p>{t("Everything older than the new period is removed within a minute: the audio, the text and the findings. This cannot be undone.")}</p>
        <div className="buttons">
          <button onClick={() => retention.current?.close()}>{t("Cancel")}</button>
          <button
            className="danger solid"
            onClick={() => {
              retention.current?.close();
              savePeriod();
            }}
          >
            {t("Save and delete")}
          </button>
        </div>
      </dialog>
    </>
  );
}
