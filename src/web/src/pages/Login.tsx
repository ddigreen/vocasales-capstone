import { ArrowRight } from "lucide-react";
import { type FormEvent, useEffect, useState } from "react";
import { type ApiError, type DemoAccount, type Role, request } from "../api";
import { ROLE } from "../format";
import { type Text, t } from "../i18n";
import { Avatar, LanguageSwitch, Mark, Notice } from "../parts/Bits";

const CAN: Record<Role, Text> = {
  representative: "Uploads calls, reviews own calls",
  manager: "Reviews the team's calls",
  analyst: "Reads and exports the numbers",
  administrator: "Deletes recordings",
};

// A fixed outline for the sign-in picture. It is decoration, not a real recording.
const PHRASE = [8, 20, 34, 52, 38, 24, 12, 30, 58, 74, 60, 42, 22, 10, 16, 36, 66, 90, 100, 84, 92, 70, 48, 64, 40, 18, 9, 22, 46, 70, 56, 32, 16, 10, 26, 44, 60, 36, 20, 12];
const BARS = [...PHRASE, ...PHRASE.slice(4, 30).reverse()];
const [FIRST, LAST] = [14, 26]; // the bars of the quoted words
/** The colours go around the spectrum: green, yellow, then the coral of the quote, pink, violet, blue, green. */
const colour = (i: number) => {
  if (i >= FIRST && i <= LAST) return "var(--coral)";
  const hue = i < FIRST ? 170 - (i / FIRST) * 115 : 375 - ((i - LAST) / (BARS.length - LAST)) * 205;
  return `oklch(0.77 0.14 ${Math.round(hue)})`;
};
/** Every bar gets its own tempo and start, so the picture moves like an equalizer and does not repeat visibly. */
const rhythm = (i: number) => ({ animationDuration: `${1.1 + ((i * 5) % 7) * 0.14}s`, animationDelay: `${-((i * 7) % 13) * 0.17}s` });

export function Login({ onSignedIn }: { onSignedIn: () => void }) {
  const [accounts, setAccounts] = useState<DemoAccount[] | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    request<DemoAccount[]>("/auth/demo-accounts").then(setAccounts, () => setAccounts([]));
  }, []);

  const enter = async (path: string, body: object) => {
    setBusy(true);
    setError(null);
    try {
      await request(path, { method: "POST", json: body });
      onSignedIn();
    } catch (e) {
      setError(e as ApiError);
      setBusy(false);
    }
  };
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    void enter("/auth/login", { email: form.get("email"), password: form.get("password") });
  };
  if (accounts === null) return null;

  const [before, objection, after] = t("We liked the software, but it’s *too expensive* for us.").split("*");
  const form = (
    <form onSubmit={submit}>
      <label>
        {t("Email")}
        <input name="email" type="email" autoComplete="username" required />
      </label>
      <label>
        {t("Password")}
        <input name="password" type="password" autoComplete="current-password" required />
      </label>
      <button className="primary" disabled={busy}>
        {t("Sign in")}
      </button>
    </form>
  );

  return (
    <div className="login">
      <section className="story">
        <div className="story-top">
          <p className="brand">
            <Mark /> VocaSales
          </p>
          <LanguageSwitch />
        </div>
        <div>
          <h1>{t("Hear why the deal was lost")}</h1>
          <p>{t("VocaSales turns a sales call into text, finds the customer's objection and plays the second it was said.")}</p>
        </div>
        <figure aria-hidden="true">
          <blockquote>
            {before}<mark>{objection}</mark>{after}
          </blockquote>
          <div className="story-wave">
            {BARS.map((h, i) => (
              <i key={i} className={i >= FIRST && i <= LAST ? "hit" : undefined} style={{ height: `${h}%`, background: colour(i), ...rhythm(i) }} />
            ))}
          </div>
        </figure>
      </section>
      <section className="enter">
        {error && <Notice tone="bad">{error.text}</Notice>}
        {accounts.length > 0 ? (
          <>
            <h2>{t("Choose who you are")}</h2>
            <p className="muted">{t("These are demo accounts of invented people. Each role sees a different part of the system.")}</p>
            <ul>
              {accounts.map((a) => (
                <li key={a.email}>
                  <button disabled={busy} onClick={() => void enter("/auth/demo-login", { email: a.email })}>
                    <Avatar name={a.full_name} large />
                    <span>
                      <strong>{a.full_name}</strong>
                      <span>
                        {t(ROLE[a.role])}, {a.team_name}
                      </span>
                      <small>{t(CAN[a.role])}</small>
                    </span>
                    <ArrowRight size={18} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ul>
            <details>
              <summary>{t("Sign in with a password")}</summary>
              {form}
            </details>
          </>
        ) : (
          <>
            <h2>{t("Sign in")}</h2>
            {form}
          </>
        )}
      </section>
    </div>
  );
}
