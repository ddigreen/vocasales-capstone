import { useRef, useState } from "react";
import { type ApiError, type Records, request } from "../api";
import { clock, moment } from "../format";
import { useData } from "../hooks";
import { Notice } from "../parts/Bits";

const ACTION: Record<string, string> = {
  "deals.imported": "Deals imported",
  "deal.updated": "Deal changed by an import",
  "transcript.checked": "Transcript checked",
  "call.deletion_requested": "Deletion requested",
  "call.content_deleted": "Recording and text removed",
};

export function RecordsPage() {
  const { data, error, reload } = useData<Records>("/records", (r) => (r.calls.some((c) => c.deleted_at && !c.content_removed) ? 1000 : null));
  const [target, setTarget] = useState<Records["calls"][number] | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const dialog = useRef<HTMLDialogElement>(null);

  const ask = (call: Records["calls"][number]) => {
    setTarget(call);
    dialog.current?.showModal();
  };
  const remove = async () => {
    dialog.current?.close();
    setProblem(null);
    try {
      await request(`/records/calls/${target!.call_id}`, { method: "DELETE" });
    } catch (e) {
      setProblem((e as ApiError).message);
    }
    reload();
  };

  return (
    <>
      <div className="title-row">
        <h1>Records</h1>
      </div>
      <p className="intro">You can delete a recording when a person withdraws consent. You cannot open or hear a call with this role.</p>
      {(error || problem) && <Notice tone="bad">{problem ?? error!.message}</Notice>}
      {data && (
        <div className="records">
          <section>
            <h2>Recordings</h2>
            {data.calls.length === 0 && <p className="empty">No recordings yet.</p>}
            <table className="list static">
              <tbody>
                {data.calls.map((c) => (
                  <tr key={c.call_id}>
                    <td>
                      {c.deal}
                      <br />
                      <small className="muted">{c.call_id.slice(0, 8)}</small>
                    </td>
                    <td>{moment(c.created_at)}</td>
                    <td className="num">{clock(c.duration_s)}</td>
                    <td className="end">
                      {c.content_removed ? (
                        <span className="muted">Removed</span>
                      ) : c.deleted_at ? (
                        <span className="muted">Removing</span>
                      ) : (
                        <button className="danger" onClick={() => ask(c)}>
                          Delete
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
          <section>
            <h2>Log</h2>
            <p className="muted">The log keeps who did what and when. It never keeps the content of a call.</p>
            <ol className="log">
              {data.audit.map((a) => (
                <li key={a.audit_id}>
                  <time>{moment(a.created_at)}</time>
                  <span>
                    {ACTION[a.action] ?? a.action}
                    {a.entity === "call" && ` (${a.entity_id.slice(0, 8)})`}
                    {a.entity === "deal" && ` (${a.entity_id})`}
                    <small className="muted"> {a.actor ?? "Speech Worker"}</small>
                  </span>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
      <dialog ref={dialog} aria-labelledby="delete-title">
        <h2 id="delete-title">Delete the recording for deal {target?.deal}?</h2>
        <p>The audio, every transcript version and all findings are removed. This cannot be undone.</p>
        <div className="buttons">
          <button onClick={() => dialog.current?.close()}>Keep it</button>
          <button className="danger solid" onClick={() => void remove()}>
            Delete the recording
          </button>
        </div>
      </dialog>
    </>
  );
}
