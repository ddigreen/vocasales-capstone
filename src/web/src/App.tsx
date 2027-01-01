import { useEffect, useState } from "react";
import { type ApiError, type Me, request } from "./api";
import { ROLE } from "./format";
import { go, useRoute } from "./hooks";
import { CallView } from "./pages/CallView";
import { Calls } from "./pages/Calls";
import { DashboardPage } from "./pages/DashboardPage";
import { Deals } from "./pages/Deals";
import { Login } from "./pages/Login";
import { RecordsPage } from "./pages/RecordsPage";
import { Mark, Notice } from "./parts/Bits";

const SECTIONS = [
  { page: "calls", title: "Calls", permission: "calls.read" },
  { page: "deals", title: "Deals", permission: "deals.read" },
  { page: "dashboard", title: "Dashboard", permission: "dashboard.read" },
  { page: "records", title: "Records", permission: "records.manage" },
];

export function App() {
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  const [failure, setFailure] = useState<string | null>(null);
  const route = useRoute();

  const load = () =>
    request<Me>("/auth/me").then(
      (user) => {
        setFailure(null);
        setMe(user);
      },
      (e: ApiError) => (e.status === 401 ? setMe(null) : setFailure(e.message)),
    );
  useEffect(() => {
    void load();
  }, []);

  if (failure) {
    return (
      <main className="page">
        <Notice tone="bad" action={<button onClick={() => void load()}>Try again</button>}>{failure}</Notice>
      </main>
    );
  }
  if (me === undefined) return null;
  if (me === null) return <Login onSignedIn={() => void load()} />;

  const allowed = SECTIONS.filter((s) => me.permissions.includes(s.permission));
  const current = allowed.find((s) => s.page === route.page) ?? allowed[0]!;
  const signOut = async () => {
    await request("/auth/logout", { method: "POST" }).catch(() => undefined);
    go("/");
    setMe(null);
  };

  return (
    <>
      <header className="top">
        <a className="brand" href="#/">
          <Mark />
          VocaSales
        </a>
        <nav aria-label="Main">
          {allowed.map((s) => (
            <a key={s.page} href={`#/${s.page}`} aria-current={s === current ? "page" : undefined}>
              {s.title}
            </a>
          ))}
        </nav>
        <div className="who">
          <span>
            <strong>{me.full_name}</strong>
            <small>
              {ROLE[me.role]}, {me.team_name}
            </small>
          </span>
          <button className="quiet on-dark" onClick={() => void signOut()}>
            Sign out
          </button>
        </div>
      </header>
      <main className="page">
        {current.page === "calls" && !route.id && <Calls me={me} />}
        {current.page === "calls" && route.id && <CallView key={route.id} id={route.id} startAt={route.query.get("t")} me={me} />}
        {current.page === "deals" && <Deals me={me} />}
        {current.page === "dashboard" && <DashboardPage me={me} />}
        {current.page === "records" && <RecordsPage />}
      </main>
    </>
  );
}
