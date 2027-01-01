import { type ChangeEvent, useState } from "react";
import { type ApiError, type Deal, type ImportError, type Me, request } from "../api";
import { day, label, money, plural } from "../format";
import { useData } from "../hooks";
import { Notice, OutcomeTag } from "../parts/Bits";

export function Deals({ me }: { me: Me }) {
  const { data: deals, error, reload } = useData<Deal[]>("/deals");
  const [result, setResult] = useState<string | null>(null);
  const [problem, setProblem] = useState<{ message: string; errors: ImportError[]; count: number } | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;
    const form = new FormData();
    form.set("file", file);
    setBusy(true);
    setResult(null);
    setProblem(null);
    try {
      const r = await request<{ rows: number; created: number; updated: number; unchanged: number }>("/deals/import", { method: "POST", form });
      setResult(`Read ${plural(r.rows, "deal")}: ${r.created} new, ${r.updated} updated, ${r.unchanged} without changes.`);
      reload();
    } catch (err) {
      const e = err as ApiError;
      setProblem({ message: e.message, errors: e.details.errors ?? [], count: e.details.error_count ?? 0 });
    }
    setBusy(false);
  };

  return (
    <>
      <div className="title-row">
        <h1>Deals</h1>
        {me.permissions.includes("deals.import") && (
          <label className={`button primary ${busy ? "disabled" : ""}`}>
            {busy ? "Importing" : "Import CSV from the CRM"}
            <input type="file" accept=".csv,text/csv" className="visually-hidden" onChange={(e) => void load(e)} disabled={busy} />
          </label>
        )}
      </div>
      {error && <Notice tone="bad" action={<button onClick={reload}>Try again</button>}>{error.message}</Notice>}
      {result && <Notice>{result}</Notice>}
      {problem && (
        <Notice tone="bad">
          <strong>{problem.message}</strong>
          {problem.errors.length > 0 && (
            <ul className="errors">
              {problem.errors.slice(0, 8).map((e, i) => (
                <li key={i}>
                  Line {e.line}, {e.field}: {e.message}
                </li>
              ))}
              {problem.count > 8 && <li>and {problem.count - 8} more</li>}
            </ul>
          )}
        </Notice>
      )}
      {deals && deals.length === 0 && (
        <p className="empty">No deals yet. A sales manager imports them from a CSV file with the columns deal_id, representative, outcome, amount, currency and close_date.</p>
      )}
      {deals && deals.length > 0 && (
        <div className="table-wrap">
          <table className="list static">
            <thead>
              <tr>
                <th>Deal</th>
                <th>Outcome</th>
                <th>Representative</th>
                <th className="num">Amount</th>
                <th>Close date</th>
                <th className="num">Calls</th>
                <th>Confirmed objections</th>
              </tr>
            </thead>
            <tbody>
              {deals.map((d) => (
                <tr key={d.deal_id}>
                  <td>{d.source_key}</td>
                  <td>
                    <OutcomeTag outcome={d.outcome} />
                  </td>
                  <td>{d.representative}</td>
                  <td className="num">{money(d.amount, d.currency)}</td>
                  <td>{day(d.close_date)}</td>
                  <td className="num">{d.calls || <span className="muted">0</span>}</td>
                  <td>
                    {d.objections.length > 0 ? (
                      <span className="counts">
                        {d.objections.map((o) => (
                          <span key={o}>
                            <i className="dot objection" /> {label(o)}
                          </span>
                        ))}
                      </span>
                    ) : d.drafts > 0 ? (
                      <span className="muted">{plural(d.drafts, "draft")} to review</span>
                    ) : null}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  );
}
