import { type FormEvent, useEffect, useState } from "react";
import { type ApiError, type DemoAccount, type Role, request } from "../api";
import { ROLE } from "../format";
import { Mark, Notice } from "../parts/Bits";

const CAN: Record<Role, string> = {
  representative: "Uploads calls and reviews own calls",
  manager: "Reviews the team's calls, imports deals",
  analyst: "Reads the dashboard and exports it",
  administrator: "Deletes recordings, cannot open a call",
};

// A fixed outline for the sign-in picture. It is decoration, not a real recording.
const BARS = [3, 6, 11, 18, 14, 8, 5, 12, 22, 30, 24, 17, 9, 4, 7, 15, 27, 36, 31, 20, 12, 6, 4, 9, 19, 28, 23, 13, 7, 5, 10, 16, 21, 14, 8, 4];

export function Login({ onSignedIn }: { onSignedIn: () => void }) {
  const [accounts, setAccounts] = useState<DemoAccount[]>([]);
  const [error, setError] = useState<string | null>(null);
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
      setError((e as ApiError).message);
      setBusy(false);
    }
  };
  const submit = (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    void enter("/auth/login", { email: form.get("email"), password: form.get("password") });
  };

  return (
    <div className="login">
      <section className="login-story">
        <p className="brand">
          <Mark /> VocaSales
        </p>
        <h1>Hear why the deal was lost.</h1>
        <p>VocaSales turns a sales call into text, finds the customer's objection and takes you to the second it was said.</p>
        <figure aria-hidden="true">
          <div className="login-bars">
            {BARS.map((h, i) => (
              <i key={i} className={i >= 15 && i <= 21 ? "hit" : undefined} style={{ height: `${h * 2.4}px` }} />
            ))}
          </div>
          <figcaption lang="ru">
            <span>0:07</span> Программа нам понравилась, но для нас это слишком дорого.
          </figcaption>
        </figure>
      </section>
      <section className="login-form">
        {error && <Notice tone="bad">{error}</Notice>}
        {accounts.length > 0 && (
          <div className="accounts">
            <h2>Demo accounts</h2>
            <p className="muted">Invented people. Each role sees a different part of the system.</p>
            <ul>
              {accounts.map((a) => (
                <li key={a.email}>
                  <button disabled={busy} onClick={() => void enter("/auth/demo-login", { email: a.email })}>
                    <strong>{a.full_name}</strong>
                    <span>
                      {ROLE[a.role]}, {a.team_name}
                    </span>
                    <small>{CAN[a.role]}</small>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
        <form onSubmit={submit}>
          <h2>Sign in with a password</h2>
          <label>
            Email
            <input name="email" type="email" autoComplete="username" required />
          </label>
          <label>
            Password
            <input name="password" type="password" autoComplete="current-password" required />
          </label>
          <button className="primary" disabled={busy}>
            Sign in
          </button>
        </form>
      </section>
    </div>
  );
}
