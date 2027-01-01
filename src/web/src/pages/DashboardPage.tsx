import { useState } from "react";
import type { Dashboard, Me, Quote } from "../api";
import { clock, label, LANGUAGE, OUTCOME, plural } from "../format";
import { useData, usePlayer } from "../hooks";
import { Notice, OutcomeTag, PlayIcon } from "../parts/Bits";

const EMPTY = { from: "", to: "", representative_id: "", outcome: "", language: "" };

export function DashboardPage({ me }: { me: Me }) {
  const [filters, setFilters] = useState(EMPTY);
  const [category, setCategory] = useState<string | null>(null);
  const query = new URLSearchParams(Object.entries(filters).filter(([, v]) => v)).toString();
  const { data, error, reload } = useData<Dashboard>(`/dashboard?${query}`);
  const filtered = query !== "";
  const set = (name: keyof typeof EMPTY) => (e: { target: { value: string } }) => setFilters({ ...filters, [name]: e.target.value });

  return (
    <>
      <div className="title-row">
        <h1>Dashboard</h1>
        {me.permissions.includes("dashboard.export") && (
          <a className="button" href={`/api/dashboard/export.csv?${query}`} download>
            Export CSV
          </a>
        )}
      </div>
      <div className="filters" role="group" aria-label="Filters">
        <label>
          Closed from
          <input type="date" value={filters.from} max={filters.to || undefined} onChange={set("from")} />
        </label>
        <label>
          to
          <input type="date" value={filters.to} min={filters.from || undefined} onChange={set("to")} />
        </label>
        <label>
          Representative
          <select value={filters.representative_id} onChange={set("representative_id")}>
            <option value="">Everyone</option>
            {data?.representatives.map((r) => (
              <option key={r.user_id} value={r.user_id}>
                {r.full_name}
              </option>
            ))}
          </select>
        </label>
        <label>
          Outcome
          <select value={filters.outcome} onChange={set("outcome")}>
            <option value="">Any</option>
            {Object.entries(OUTCOME).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        <label>
          Call language
          <select value={filters.language} onChange={set("language")}>
            <option value="">Any</option>
            {Object.entries(LANGUAGE).map(([k, v]) => (
              <option key={k} value={k}>
                {v}
              </option>
            ))}
          </select>
        </label>
        {filtered && (
          <button className="quiet" onClick={() => setFilters(EMPTY)}>
            Clear filters
          </button>
        )}
      </div>
      {error && <Notice tone="bad" action={<button onClick={reload}>Try again</button>}>{error.message}</Notice>}
      {data && (
        <>
          <section className="headline">
            <p className="lead">
              {data.deals.lost === 0 ? (
                "No lost deals in this selection."
              ) : (
                <>
                  <strong>{data.explained_losses}</strong> of <strong>{data.deals.lost}</strong> lost{" "}
                  {data.deals.lost === 1 ? "deal has" : "deals have"} a confirmed objection.
                </>
              )}
            </p>
            <dl>
              <div>
                <dt>Deals</dt>
                <dd>{data.deals.total}</dd>
              </div>
              <div>
                <dt>Win rate</dt>
                <dd>{data.deals.win_rate === null ? <span className="na">Not available</span> : `${Math.round(data.deals.win_rate * 100)}%`}</dd>
              </div>
              <div>
                <dt>Deals with a call</dt>
                <dd>{data.deals.with_calls}</dd>
              </div>
              <div>
                <dt>Findings to review</dt>
                <dd>{data.drafts > 0 ? <a href="#/calls">{data.drafts}</a> : 0}</dd>
              </div>
            </dl>
          </section>
          <div className="dash">
            <Objections data={data} selected={category} onSelect={setCategory} />
            <Quotes quotes={data.quotes.filter((q) => !category || q.category === category)} category={category} />
          </div>
          <details className="definitions">
            <summary>How these numbers are counted</summary>
            <dl>
              {Object.entries(data.definitions).map(([name, text]) => (
                <div key={name}>
                  <dt>{name.replaceAll("_", " ")}</dt>
                  <dd>{text}</dd>
                </div>
              ))}
            </dl>
          </details>
        </>
      )}
    </>
  );
}

/** A table whose cells carry bars, so the chart and its table view are the same thing. */
function Objections({ data, selected, onSelect }: { data: Dashboard; selected: string | null; onSelect: (c: string | null) => void }) {
  const rows = data.objections;
  const most = Math.max(1, ...rows.map((r) => r.lost + r.won + r.open));
  const size = (n: number) => `${(n / most) * 100}%`;
  return (
    <section className="objections">
      <h2>Confirmed objections by deal outcome</h2>
      <p className="legend">
        <span>
          <i className="key lost" /> Lost deals
        </span>
        <span>
          <i className="key won" /> Won deals
        </span>
        <span>
          <i className="key open" /> Open deals
        </span>
      </p>
      <table>
        <thead>
          <tr>
            <th>Objection</th>
            <th aria-hidden="true" />
            <th className="num">Lost</th>
            <th className="num">Won</th>
            <th className="num">Open</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const total = r.lost + r.won + r.open;
            return (
              <tr key={r.category} className={selected === r.category ? "selected" : undefined}>
                <th scope="row">
                  <button disabled={total === 0} aria-pressed={selected === r.category} onClick={() => onSelect(selected === r.category ? null : r.category)}>
                    {label(r.category)}
                  </button>
                </th>
                <td className="bar" aria-hidden="true">
                  {r.lost > 0 && <i className="lost" style={{ width: size(r.lost) }} />}
                  {r.won > 0 && <i className="won" style={{ width: size(r.won) }} />}
                  {r.open > 0 && <i className="open" style={{ width: size(r.open) }} />}
                </td>
                <td className="num">{r.lost}</td>
                <td className="num">{r.won}</td>
                <td className="num">{r.open}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
      <p className="muted">Choose an objection to see only its quotes. A deal counts once for each objection.</p>
    </section>
  );
}

function Quotes({ quotes, category }: { quotes: Quote[]; category: string | null }) {
  const [current, setCurrent] = useState<Quote | null>(null);
  const player = usePlayer(current ? `/api/calls/${current.call_id}/audio` : null);
  const listen = (q: Quote) => {
    if (current?.finding_id === q.finding_id && player.playing) return player.toggle();
    const sameCall = current?.call_id === q.call_id;
    setCurrent(q);
    // A new recording must be attached to the player before it can start.
    if (sameCall) player.play(q.start_s, q.end_s);
    else requestAnimationFrame(() => player.play(q.start_s, q.end_s));
  };
  return (
    <section className="quotes">
      <h2>What customers said{category && `: ${label(category).toLowerCase()}`}</h2>
      <audio {...player.audioProps} />
      {quotes.length === 0 ? (
        <p className="muted">No confirmed objection here yet. Review drafts on the Calls page to fill this list.</p>
      ) : (
        <ul>
          {quotes.map((q) => {
            const on = current?.finding_id === q.finding_id && player.playing;
            return (
              <li key={q.finding_id}>
                <button className="play small" onClick={() => listen(q)} aria-label={`${on ? "Pause" : "Listen to"} the quote from deal ${q.deal}`}>
                  <PlayIcon playing={on} />
                </button>
                <div>
                  <blockquote>{q.quote}</blockquote>
                  <p>
                    <a href={`#/calls/${q.call_id}?t=${q.finding_id}`}>
                      {q.deal} at {clock(q.start_s)}
                    </a>
                    <OutcomeTag outcome={q.outcome} />
                    <span>{label(q.category)}</span>
                  </p>
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {quotes.length > 0 && <p className="muted">{plural(quotes.length, "quote")}. Every quote was confirmed by a person.</p>}
    </section>
  );
}
