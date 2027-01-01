import { Download, X } from "lucide-react";
import { useState } from "react";
import type { Dashboard, Me, Quote } from "../api";
import { clock, label, LANGUAGE, money, OUTCOME, type Period, periodDays, PERIODS } from "../format";
import { useData, usePlayer } from "../hooks";
import { count, lang, t } from "../i18n";
import { CategoryIcon, FindingChip, Notice, OutcomeTag, PlayIcon } from "../parts/Bits";
import { Tip } from "../parts/Tip";
import { DEFINITIONS_RU } from "../ru";

const EMPTY = { representative_id: "", outcome: "", language: "" };

export function DashboardPage({ me }: { me: Me }) {
  const [filters, setFilters] = useState(EMPTY);
  const [period, setPeriod] = useState<Period>("all");
  const [dates, setDates] = useState({ from: "", to: "" });
  const [category, setCategory] = useState<string | null>(null);
  const range = period === "custom" ? dates : periodDays(period);
  const query = new URLSearchParams(Object.entries({ ...range, ...filters }).filter(([, v]) => v)).toString();
  const { data, error, reload } = useData<Dashboard>(`/dashboard?${query}`);
  const set = (name: keyof typeof EMPTY) => (e: { target: { value: string } }) => setFilters({ ...filters, [name]: e.target.value });

  return (
    <>
      <div className="title-row">
        <h1>{t("Dashboard")}</h1>
        {me.permissions.includes("dashboard.export") && (
          <a className="button" href={`/api/dashboard/export.csv?${query}`} download>
            <Download size={18} aria-hidden="true" /> {t("Export CSV")}
          </a>
        )}
      </div>
      <div className="toolbar" role="group" aria-label={t("Filters")}>
        <select aria-label={t("Close date")} value={period} onChange={(e) => setPeriod(e.target.value as Period)}>
          {Object.entries(PERIODS).map(([k, v]) => (
            <option key={k} value={k}>
              {t(v)}
            </option>
          ))}
        </select>
        {period === "custom" && (
          <>
            <input type="date" aria-label={t("Closed from")} value={dates.from} max={dates.to || undefined} onChange={(e) => setDates({ ...dates, from: e.target.value })} />
            <input type="date" aria-label={t("Closed to")} value={dates.to} min={dates.from || undefined} onChange={(e) => setDates({ ...dates, to: e.target.value })} />
          </>
        )}
        <select aria-label={t("Representative")} value={filters.representative_id} onChange={set("representative_id")}>
          <option value="">{t("All representatives")}</option>
          {data?.representatives.map((r) => (
            <option key={r.user_id} value={r.user_id}>
              {r.full_name}
            </option>
          ))}
        </select>
        <select aria-label={t("Outcome")} value={filters.outcome} onChange={set("outcome")}>
          <option value="">{t("Any outcome")}</option>
          {Object.entries(OUTCOME).map(([k, v]) => (
            <option key={k} value={k}>
              {t(v)}
            </option>
          ))}
        </select>
        <select aria-label={t("Call language")} value={filters.language} onChange={set("language")}>
          <option value="">{t("All languages")}</option>
          {Object.entries(LANGUAGE).map(([k, v]) => (
            <option key={k} value={k}>
              {t(v)}
            </option>
          ))}
        </select>
        {query !== "" && (
          <button
            className="quiet"
            onClick={() => {
              setFilters(EMPTY);
              setPeriod("all");
            }}
          >
            <X size={16} aria-hidden="true" /> {t("Clear")}
          </button>
        )}
      </div>
      {error && (
        <Notice tone="bad" action={<button onClick={reload}>{t("Try again")}</button>}>
          {error.text}
        </Notice>
      )}
      {data && (
        <>
          <LostDeals data={data} />
          <Numbers data={data} />
          <div className="dash">
            <Objections data={data} selected={category} onSelect={setCategory} />
            <Quotes quotes={data.quotes.filter((q) => !category || q.category === category)} category={category} />
          </div>
          <details className="definitions">
            <summary>{t("How these numbers are counted")}</summary>
            <dl>
              {Object.entries(data.definitions).map(([name, english]) => {
                const [title, text] = (lang() === "ru" && DEFINITIONS_RU[name]) || [name.replaceAll("_", " "), english];
                return (
                  <div key={name}>
                    <dt>{title}</dt>
                    <dd>{text}</dd>
                  </div>
                );
              })}
            </dl>
          </details>
        </>
      )}
    </>
  );
}

const MOST_TILES = 12;

/** Every lost deal is one tile. A filled tile has a reason that a person confirmed. */
function LostDeals({ data }: { data: Dashboard }) {
  if (data.deals.lost === 0) {
    return (
      <section className="losses">
        <h2>{t("No lost deals in this selection")}</h2>
      </section>
    );
  }
  const unknown = data.deals.lost - data.explained_losses;
  const all = data.lost_deals;
  const shown = all.length > MOST_TILES ? all.slice(1 - MOST_TILES) : all; // the newest ones and one tile for the rest
  return (
    <section className="losses" data-hint="losses">
      <div>
        <h2>
          {t(data.deals.lost === 1 ? "{n} of {deals} has a confirmed objection" : "{n} of {deals} have a confirmed objection", {
            n: data.explained_losses,
            deals: count(data.deals.lost, "lostDealOf"),
          })}
        </h2>
        <p>{unknown === 0
            ? t("Every lost deal has an objection that a person confirmed.")
            : unknown === 1
              ? t("The other one has none yet.")
              : t("The other {n} have none yet.", { n: unknown })}</p>
      </div>
      <ul>
        {shown.map((d) => {
          const known = d.reasons.length > 0;
          const inside = (
            <>
              <strong>{known ? d.reasons.map(label).join(", ") : d.drafts > 0 ? t("{n} to review", { n: d.drafts }) : t(d.call_id ? "Nothing found" : "No call")}</strong>
              <span>{d.deal}</span>
              <small>{money(d.amount, d.currency)}</small>
            </>
          );
          const look = known ? "known" : d.drafts > 0 ? "drafts" : "unknown";
          return <li key={d.deal}>{d.call_id ? <a className={look} href={`#/calls/${d.call_id}`}>{inside}</a> : <div className={look}>{inside}</div>}</li>;
        })}
        {shown.length < all.length && (
          <li>
            <a href="#/deals">
              <strong>{t("{n} more", { n: all.length - shown.length })}</strong>
              <span>{t("See all deals")}</span>
            </a>
          </li>
        )}
      </ul>
    </section>
  );
}

function Numbers({ data }: { data: Dashboard }) {
  const { total, won, lost, open, with_calls: withCalls, win_rate: rate } = data.deals;
  const share = (n: number) => `${total ? (n / total) * 100 : 0}%`;
  return (
    <section className="numbers" aria-label={t("Key numbers")} data-hint="numbers">
      <div>
        <h3>{t("Deals")}</h3>
        <strong>{total}</strong>
        <div className="split" aria-hidden="true">
          <i className="won" style={{ width: share(won) }} />
          <i className="lost-part" style={{ width: share(lost) }} />
          <i className="open" style={{ width: share(open) }} />
        </div>
        <p>
          {t("{won} won, {lost} lost, {open} open", { won, lost, open })}
        </p>
      </div>
      <div>
        <h3>
          {t("Win rate")} <Tip>{t("Won deals divided by all closed deals. Open deals are not counted.")}</Tip>
        </h3>
        <strong>{rate === null ? t("Not available") : `${Math.round(rate * 100)}%`}</strong>
        <div className="split" aria-hidden="true">
          <i className="won" style={{ width: `${(rate ?? 0) * 100}%` }} />
        </div>
        <p>
          {t("{won} of {closed} closed deals", { won, closed: won + lost })}
        </p>
      </div>
      <div>
        <h3>
          {t("Deals with a call")} <Tip>{t("Only these deals can show what the customer said.")}</Tip>
        </h3>
        <strong>{withCalls}</strong>
        <div className="split" aria-hidden="true">
          <i className="won" style={{ width: share(withCalls) }} />
        </div>
        <p>{t("{n} without a recording", { n: total - withCalls })}</p>
      </div>
      <div>
        <h3>
          {t("Findings to review")} <Tip>{t("The system suggested them. They are not counted until a person confirms them.")}</Tip>
        </h3>
        <strong>{data.drafts}</strong>
        <p>{data.drafts > 0 ? <a href="#/calls?review">{t("Open the calls")}</a> : t("Everything is reviewed")}</p>
      </div>
    </section>
  );
}

/** A table whose cells carry bars, so the chart and its table view are the same thing. */
function Objections({ data, selected, onSelect }: { data: Dashboard; selected: string | null; onSelect: (c: string | null) => void }) {
  const rows = data.objections;
  const most = Math.max(1, ...rows.map((r) => r.lost + r.won + r.open));
  const size = (n: number) => `${(n / most) * 100}%`;
  return (
    <section className="objections" data-hint="reasons">
      <h2>{t("What customers object to")}</h2>
      <p className="muted">{t("Deals with a confirmed objection. Choose a row to see its quotes.")}</p>
      <table>
        <thead>
          <tr>
            <th>{t("Objection")}</th>
            <th aria-hidden="true" />
            <th className="num">
              <i className="lost-part" /> {t("Lost#total")}
            </th>
            <th className="num">
              <i className="won" /> {t("Won#total")}
            </th>
            <th className="num">
              <i className="open" /> {t("Open#total")}
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => {
            const total = r.lost + r.won + r.open;
            return (
              <tr key={r.category} className={selected === r.category ? "selected" : undefined}>
                <th scope="row">
                  <button disabled={total === 0} aria-pressed={selected === r.category} onClick={() => onSelect(selected === r.category ? null : r.category)}>
                    <CategoryIcon category={r.category} size={18} /> {label(r.category)}
                  </button>
                </th>
                <td className="bar" aria-hidden="true">
                  <div>
                    {r.lost > 0 && <i className="lost-part" style={{ width: size(r.lost) }} />}
                    {r.won > 0 && <i className="won" style={{ width: size(r.won) }} />}
                    {r.open > 0 && <i className="open" style={{ width: size(r.open) }} />}
                  </div>
                </td>
                {[r.lost, r.won, r.open].map((n, i) => (
                  <td key={i} className={`num ${n === 0 ? "zero" : ""}`}>
                    {n}
                  </td>
                ))}
              </tr>
            );
          })}
        </tbody>
      </table>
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
      <h2>{category ? t("What customers said: {category}", { category: label(category).toLowerCase() }) : t("What customers said")}</h2>
      <p className="muted">{quotes.length > 0 ? t("{quotes}, each confirmed by a person.", { quotes: count(quotes.length, "quote") }) : t("No confirmed objection here yet.")}</p>
      <audio {...player.audioProps} />
      <ul>
        {quotes.map((q, i) => {
          const on = current?.finding_id === q.finding_id && player.playing;
          const done = on ? Math.min(1, Math.max(0, (player.time - q.start_s) / (q.end_s - q.start_s))) : 0;
          return (
            <li key={q.finding_id} data-hint={i === 0 ? "quote" : undefined} className={on ? "on" : undefined}>
              <button className="play small" onClick={() => listen(q)} aria-label={t(on ? "Pause the quote from deal {deal}" : "Listen to the quote from deal {deal}", { deal: q.deal })}>
                <PlayIcon playing={on} />
              </button>
              <div>
                <blockquote>{q.quote}</blockquote>
                {on && <progress value={done} max={1} aria-label={t("Playing")} />}
                <p>
                  <a href={`#/calls/${q.call_id}?t=${q.finding_id}`}>
                    {t("{deal} at {time}", { deal: q.deal, time: clock(q.start_s) })}
                  </a>
                  <OutcomeTag outcome={q.outcome} />
                  <FindingChip type="objection" category={q.category} />
                </p>
              </div>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
