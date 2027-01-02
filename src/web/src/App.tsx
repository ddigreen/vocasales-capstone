import { Archive, AudioLines, Briefcase, ChartColumn, CircleQuestionMark, LogOut, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { type ApiError, type Me, request, type SystemStatus } from "./api";
import { ROLE } from "./format";
import { go, useData, useRoute } from "./hooks";
import { type Text, t, useLang } from "./i18n";
import { CallView } from "./pages/CallView";
import { Calls } from "./pages/Calls";
import { DashboardPage } from "./pages/DashboardPage";
import { Deals } from "./pages/Deals";
import { Login } from "./pages/Login";
import { RecordsPage } from "./pages/RecordsPage";
import { Avatar, LanguageSwitch, Mark, Notice } from "./parts/Bits";
import { Hints } from "./parts/Hints";
import { UploadDialog, type UploadStart } from "./parts/UploadDialog";

const SECTIONS: { page: string; title: Text; permission: string; Icon: typeof Archive }[] = [
  { page: "dashboard", title: "Dashboard", permission: "dashboard.read", Icon: ChartColumn },
  { page: "calls", title: "Calls", permission: "calls.read", Icon: AudioLines },
  { page: "deals", title: "Deals", permission: "deals.read", Icon: Briefcase },
  { page: "records", title: "Records", permission: "records.manage", Icon: Archive },
];

export function App() {
  useLang();
  const [me, setMe] = useState<Me | null | undefined>(undefined);
  const [failure, setFailure] = useState<ApiError | null>(null);
  const [upload, setUpload] = useState<UploadStart | null>(null);
  const [asked, setAsked] = useState(0); // how many times the person pressed "Show hints"
  const route = useRoute();
  const { data: system } = useData<SystemStatus>(me ? "/system" : null, () => 4000);
  const canUpload = me?.permissions.includes("calls.upload") ?? false;
  const dragging = useFileDrop(canUpload && upload === null, (file) => setUpload({ file }));

  const load = () =>
    request<Me>("/auth/me").then(
      (user) => {
        setFailure(null);
        setMe(user);
      },
      (e: ApiError) => (e.status === 401 ? setMe(null) : setFailure(e)),
    );
  useEffect(() => {
    void load();
  }, []);

  if (failure) {
    return (
      <main className="page">
        <Notice tone="bad" action={<button onClick={() => void load()}>{t("Try again")}</button>}>
          {failure.text}
        </Notice>
      </main>
    );
  }
  if (me === undefined) return null;
  if (me === null) return <Login onSignedIn={() => void load()} />;

  const allowed = SECTIONS.filter((s) => me.permissions.includes(s.permission));
  const current = allowed.find((s) => s.page === route.page) ?? allowed[0]!;
  const place = current.page === "calls" && route.id ? "call" : current.page;
  const signOut = async () => {
    await request("/auth/logout", { method: "POST" }).catch(() => undefined);
    go("/");
    setMe(null);
  };

  return (
    <div className="app">
      <header className="side">
        <a className="brand" href="#/">
          <Mark /> VocaSales
        </a>
        {canUpload && (
          <button className="upload-main" onClick={() => setUpload({})}>
            <Upload size={22} aria-hidden="true" /> <span>{t("Upload a call")}</span>
          </button>
        )}
        <nav aria-label={t("Main")} className={canUpload ? "with-upload" : undefined}>
          {allowed.map(({ page, title, Icon }) => (
            <a key={page} href={`#/${page}`} aria-current={page === current.page ? "page" : undefined}>
              <Icon size={20} aria-hidden="true" /> {t(title)}
            </a>
          ))}
        </nav>
        <div className="side-tools">
          {system && (
            <p className={`worker ${system.worker_online ? "on" : ""}`}>
              <i aria-hidden="true" />
              <span>
                {t(system.worker_online ? "Speech recognition is on" : "Speech recognition is off")}
                {system.worker_online && system.model_name && <small>{system.model_name}</small>}
              </span>
            </p>
          )}
          <button className="show-hints" onClick={() => setAsked(asked + 1)}>
            <CircleQuestionMark size={20} aria-hidden="true" /> <span>{t("Show hints")}</span>
          </button>
          <LanguageSwitch />
        </div>
        <div className="who">
          <Avatar name={me.full_name} />
          <span>
            <strong>{me.full_name}</strong>
            <small>{t(ROLE[me.role])}</small>
            <small>{me.team_name}</small>
          </span>
          <button className="icon" onClick={() => void signOut()} aria-label={t("Sign out")} title={t("Sign out")}>
            <LogOut size={18} aria-hidden="true" />
          </button>
        </div>
      </header>
      <main className="page">
        {place === "calls" && (
          <Calls
            key={route.query.toString()}
            system={system}
            startWords={route.query.get("q") ?? ""}
            startTab={route.query.has("review") ? "review" : "all"}
            onUpload={canUpload ? setUpload : null}
          />
        )}
        {place === "call" && <CallView key={route.id} id={route.id!} query={route.query} me={me} />}
        {place === "deals" && <Deals me={me} onUpload={canUpload ? setUpload : null} />}
        {place === "dashboard" && <DashboardPage me={me} />}
        {place === "records" && <RecordsPage />}
      </main>
      <Hints key={`${place}-${asked}`} place={place} asked={asked > 0} quiet={upload !== null || route.query.size > 0} />
      {dragging && <div className="drop-anywhere">{t("Drop the recording to upload it")}</div>}
      {upload && (
        <UploadDialog
          start={upload}
          onClose={() => setUpload(null)}
          onDone={(id) => {
            setUpload(null);
            go(`/calls/${id}`);
          }}
        />
      )}
    </div>
  );
}

/** A file can be dropped on any part of the window. Returns true while a file is above the window. */
function useFileDrop(active: boolean, onFile: (file: File) => void): boolean {
  const [over, setOver] = useState(false);
  const receive = useRef(onFile);
  receive.current = onFile;
  useEffect(() => {
    if (!active) return;
    const drag = (e: DragEvent) => {
      if (!e.dataTransfer?.types.includes("Files")) return;
      e.preventDefault();
      setOver(true);
    };
    const leave = (e: DragEvent) => {
      if (e.relatedTarget === null) setOver(false);
    };
    const drop = (e: DragEvent) => {
      e.preventDefault();
      setOver(false);
      const file = e.dataTransfer?.files[0];
      if (file) receive.current(file);
    };
    window.addEventListener("dragover", drag);
    window.addEventListener("dragleave", leave);
    window.addEventListener("drop", drop);
    return () => {
      setOver(false);
      window.removeEventListener("dragover", drag);
      window.removeEventListener("dragleave", leave);
      window.removeEventListener("drop", drop);
    };
  }, [active]);
  return over;
}
