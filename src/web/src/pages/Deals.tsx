import { FileUp, Upload } from "lucide-react";
import { type ChangeEvent, useState } from "react";
import { type ApiError, type Deal, type Me, type Outcome, request } from "../api";
import { day, money } from "../format";
import { useData } from "../hooks";
import { count, errorText, type Text, t } from "../i18n";
import { Avatar, FindingChip, Notice, OutcomeTag } from "../parts/Bits";
import { Tip } from "../parts/Tip";
import type { UploadStart } from "../parts/UploadDialog";

const TABS: [Outcome | "", Text][] = [["", "All"], ["lost", "Lost#many"], ["won", "Won#many"], ["open", "Open#many"]];

interface Result {
  rows: number;
  created: number;
  updated: number;
  unchanged: number;
}

export function Deals({ me, onUpload }: { me: Me; onUpload: ((start: UploadStart) => void) | null }) {
  const { data: deals, error, reload } = useData<Deal[]>("/deals");
  const [outcome, setOutcome] = useState<Outcome | "">("");
  const [result, setResult] = useState<Result | null>(null);
  const [problem, setProblem] = useState<ApiError | null>(null);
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
      setResult(await request<Result>("/deals/import", { method: "POST", form }));
      reload();
    } catch (err) {
      setProblem(err as ApiError);
    }
    setBusy(false);
  };
  const errors = problem?.details.errors ?? [];
  const errorCount = problem?.details.error_count ?? 0;
  const shown = (deals ?? []).filter((d) => !outcome || d.outcome === outcome);

  const withoutCall = shown.find((d) => d.calls === 0);
  const callExample = shown.find((d) => d.calls > 0) ?? shown[0];

  return (
    <>
      <div className="title-row">
        <h1>{t("Deals")}</h1>
        {me.permissions.includes("deals.import") && (
          <label className={`button primary ${busy ? "disabled" : ""}`} data-hint="import">
            <FileUp size={18} aria-hidden="true" /> {t(busy ? "Importing" : "Import CSV from the CRM")}
            <input type="file" accept=".csv,text/csv" className="visually-hidden" onChange={(e) => void load(e)} disabled={busy} />
          </label>
        )}
      </div>
      {error && (
        <Notice tone="bad" action={<button onClick={reload}>{t("Try again")}</button>}>
          {error.text}
        </Notice>
      )}
      {result && <Notice tone="good">{t("Read {deals}: {created} new, {updated} updated, {unchanged} without changes.", { ...result, deals: count(result.rows, "deal") })}</Notice>}
      {problem && (
        <Notice tone="bad">
          <strong>{problem.text}</strong>
          {errors.length > 0 && (
            <ul className="errors">
              {errors.slice(0, 8).map((e, i) => (
                <li key={i}>
                  {t("Line {line}, {field}: {message}", { line: e.line, field: e.field, message: errorText(e.code, e.message) })}
                </li>
              ))}
              {errorCount > 8 && <li>{t("and {n} more", { n: errorCount - 8 })}</li>}
            </ul>
          )}
        </Notice>
      )}
      {deals && deals.length === 0 && (
        <div className="empty">
          <p>{t("No deals yet. A sales manager imports them from a CSV file with the columns deal_id, representative, outcome, amount, currency and close_date.")}</p>
        </div>
      )}
      {deals && deals.length > 0 && (
        <>
          <div className="toolbar">
            <div className="tabs" role="group" aria-label={t("Show deals")}>
              {TABS.map(([key, name]) => (
                <button key={key} aria-pressed={outcome === key} onClick={() => setOutcome(key)}>
                  {t(name)} <span>{key ? deals.filter((d) => d.outcome === key).length : deals.length}</span>
                </button>
              ))}
            </div>
          </div>
          <div className="table-wrap deals">
            <table>
              <thead>
                <tr>
                  <th>{t("Deal")}</th>
                  <th>{t("Representative")}</th>
                  <th className="num">{t("Amount")}</th>
                  <th>{t("Close date")}</th>
                  <th>{t("Calls")}</th>
                  <th>
                    {t("Confirmed objections")} <Tip>{t("Reasons that a person heard in the recording and confirmed. Suggestions of the system are not shown as reasons.")}</Tip>
                  </th>
                </tr>
              </thead>
              <tbody>
                {shown.map((d) => (
                  <tr key={d.deal_id}>
                    <td className="deal-key">
                      <strong>{d.source_key}</strong> <OutcomeTag outcome={d.outcome} />
                    </td>
                    <td data-label={t("Representative")}>
                      <span className="person">
                        <Avatar name={d.representative} /> {d.representative}
                      </span>
                    </td>
                    <td className="num" data-label={t("Amount")}>{money(d.amount, d.currency)}</td>
                    <td data-label={t("Close date")}>{day(d.close_date)}</td>
                    <td data-label={t("Calls")} data-hint={d === callExample ? "deal-call" : undefined}>
                      {d.calls > 0 ? (
                        <a href={`#/calls?q=${encodeURIComponent(d.source_key)}`}>{count(d.calls, "call")}</a>
                      ) : onUpload ? (
                        <button data-hint={d === withoutCall ? "deal-upload" : undefined} onClick={() => onUpload({ deal: d.source_key })}>
                          <Upload size={16} aria-hidden="true" /> {t("Upload")}
                        </button>
                      ) : (
                        <span className="muted">{t("No call")}</span>
                      )}
                    </td>
                    <td className="deal-reasons" data-label={t("Confirmed objections")}>
                      <span className="chips">
                        {d.objections.length === 0 && !d.drafts && <span className="muted">—</span>}
                        {d.objections.map((o) => (
                          <FindingChip key={o} type="objection" category={o} />
                        ))}
                        {d.objections.length === 0 && d.drafts > 0 && <span className="to-review">{t("{n} to review", { n: d.drafts })}</span>}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
