import { ArrowLeft, Banknote, CalendarDays, Languages, LoaderCircle, RotateCcw, RotateCw, User } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { type ApiError, type CallPage, type Finding, type Me, request, type Segment } from "../api";
import { clock, LANGUAGE, moment, money } from "../format";
import { useData, usePlayer } from "../hooks";
import { count, type Text, t } from "../i18n";
import { Notice, OutcomeTag, PlayIcon } from "../parts/Bits";
import { FindingCard } from "../parts/FindingCard";
import { Transcript } from "../parts/Transcript";
import { Waveform } from "../parts/Waveform";

const RATES = [1, 1.25, 1.5, 0.75];

export function CallView({ id, query, me }: { id: string; query: URLSearchParams; me: Me }) {
  const { data: call, error, reload } = useData<CallPage>(`/calls/${id}`, (c) =>
    c.status === "queued" || c.status === "processing" ? 700 : c.extracting ? 600 : null,
  );
  const ready = call?.status === "completed" && call.transcript !== null;
  const player = usePlayer(ready ? `/api/calls/${id}/audio` : null);
  const [active, setActive] = useState<number | null>(null);
  const [problem, setProblem] = useState<ApiError | null>(null);
  const jumped = useRef(false);

  const pick = (f: Finding, scroll = false) => {
    setActive(f.finding_id);
    if (f.start_s !== null && f.end_s !== null) player.play(f.start_s, f.end_s);
    if (scroll) document.getElementById(`finding-${f.finding_id}`)?.scrollIntoView({ block: "nearest" });
  };

  // A link can point to a finding (?t=) or to a second of the recording (?s=).
  useEffect(() => {
    if (!ready || jumped.current) return;
    jumped.current = true;
    const finding = call.findings.find((f) => f.finding_id === Number(query.get("t")));
    if (finding) pick(finding, true);
    else if (query.has("s")) player.play(Number(query.get("s")));
  });

  if (error && !call) {
    return (
      <Notice tone="bad" action={<a href="#/calls">{t("Back to calls")}</a>}>
        {error.text}
      </Notice>
    );
  }
  if (!call) return null;

  const canReview = me.permissions.includes("calls.review");
  const locked = call.transcript_check === "required" ? t("Check the transcript against the audio first.") : null;
  const reviewed = call.findings.filter((f) => f.status !== "draft").length;

  const markChecked = async () => {
    setProblem(null);
    try {
      await request(`/calls/${id}/transcript-check`, { method: "POST", json: { expected_version: call.transcript!.version } });
    } catch (e) {
      setProblem(e as ApiError);
    }
    reload();
  };

  const list = (type: Finding["type"], title: Text, empty: Text) => {
    const items = call.findings.filter((f) => f.type === type);
    return (
      <section>
        <h2>{t(title)}</h2>
        {items.length === 0 ? (
          <p className="muted">{t(empty)}</p>
        ) : (
          <ul>
            {items.map((f) => (
              <FindingCard first={f === (call.findings.find((x) => x.type === "objection") ?? call.findings[0])} key={`${f.finding_id}-${f.revision}`} finding={f} canReview={canReview} locked={locked} active={f.finding_id === active} onPlay={() => pick(f)} onChanged={reload} />
            ))}
          </ul>
        )}
      </section>
    );
  };

  return (
    <>
      <div className="call-head">
        <a className="back" href="#/calls">
          <ArrowLeft size={16} aria-hidden="true" /> {t("All calls")}
        </a>
        <h1>
          {t("Call for deal {deal}", { deal: call.deal })} <OutcomeTag outcome={call.outcome} />
        </h1>
        <p className="facts">
          <span>
            <User size={16} aria-hidden="true" /> {call.representative}
          </span>
          <span>
            <CalendarDays size={16} aria-hidden="true" /> {moment(call.recorded_at)}
          </span>
          <span>
            <Languages size={16} aria-hidden="true" /> {t(LANGUAGE[call.language])}
          </span>
          <span>
            <Banknote size={16} aria-hidden="true" /> {money(call.amount, call.currency)}
          </span>
          {call.is_synthetic && <span className="state plain">{t("Computer voices, not a real customer")}</span>}
        </p>
      </div>

      {!ready && <Processing call={call} />}

      {ready && (
        <>
          <section className="player" aria-label={t("Recording")} data-hint="player">
            <audio {...player.audioProps} />
            <Waveform peaks={call.waveform ?? []} duration={call.duration_s} time={player.time} findings={call.findings} active={active} onSeek={player.seek} onPick={(f) => pick(f, true)} />
            <div className="controls">
              <button className="icon" onClick={() => player.seek(player.time - 5)} aria-label={t("Back 5 seconds")} title={t("Back 5 seconds")}>
                <RotateCcw size={20} aria-hidden="true" />
              </button>
              <button className="play" onClick={player.toggle} aria-label={t(player.playing ? "Pause" : "Play the call")}>
                <PlayIcon playing={player.playing} size={22} />
              </button>
              <button className="icon" onClick={() => player.seek(player.time + 5)} aria-label={t("Forward 5 seconds")} title={t("Forward 5 seconds")}>
                <RotateCw size={20} aria-hidden="true" />
              </button>
              <p className="clock">
                {clock(player.time)} <span>/ {clock(call.duration_s)}</span>
              </p>
              <button className="rate" onClick={() => player.setRate(RATES[(RATES.indexOf(player.rate) + 1) % RATES.length]!)} aria-label={t("Speed {n}, change", { n: player.rate })}>
                {player.rate}×
              </button>
              <p className="key">
                <span className="objection">{t("Objection")}</span> <span className="action">{t("Next action")}</span>
              </p>
            </div>
          </section>

          {problem && <Notice tone="bad">{problem.text}</Notice>}
          {locked && (
            <Notice
              tone="warn"
              action={
                canReview ? (
                  <button className="primary" onClick={() => void markChecked()}>
                    {t("Transcript matches the audio")}
                  </button>
                ) : undefined
              }
            >
              <span data-hint="check">
                <strong>{t("Check the transcript first.")}</strong>{" "}
                {t(
                  call.language === "kk"
                    ? "The model makes many mistakes in Kazakh speech. Listen, correct the text, then confirm the findings."
                    : "The model makes many mistakes in mixed speech. Listen, correct the text, then confirm the findings.",
                )}
              </span>
            </Notice>
          )}

          <div className="call-body">
            <Transcript
              call={call}
              time={player.time}
              playing={player.playing}
              active={call.findings.find((f) => f.finding_id === active) ?? null}
              canEdit={canReview}
              onPlay={(s: Segment) => {
                setActive(null);
                player.play(s.start_s, s.end_s);
              }}
              onSaved={reload}
            />
            <aside className="findings" aria-label={t("Findings")} aria-busy={call.extracting}>
              {call.findings.length > 0 && (
                <div className="review-progress">
                  <p>
                    <strong>{t("{done} of {total}", { done: reviewed, total: call.findings.length })}</strong> {t("reviewed")}
                  </p>
                  <progress value={reviewed} max={call.findings.length} aria-label={t("Reviewed findings")} />
                </div>
              )}
              {call.extracting && (
                <p className="searching">
                  <LoaderCircle size={16} aria-hidden="true" /> {t("Looking for findings in the corrected text")}
                </p>
              )}
              {list("objection", "Objections", "No objection was found. The model can miss one, so listen to unclear places.")}
              {list("action", "Next actions", "No next action was found.")}
            </aside>
          </div>
        </>
      )}
    </>
  );
}

const STAGES: Text[] = ["Saved", "In the queue", "Speech to text", "Findings"];

function Processing({ call }: { call: CallPage }) {
  if (call.status === "failed") {
    return (
      <section className="processing failed">
        <h2>{t("This recording could not be processed")}</h2>
        <p>{t("The system tried {times} and stopped.", { times: count(call.attempts, "timeAfter") })}</p>
        <p>{t("Reason: {error}", { error: call.error ?? "" })}</p>
      </section>
    );
  }
  const stage = call.status === "queued" ? 1 : 2;
  return (
    <section className="processing" aria-live="polite">
      <div className="pulse" aria-hidden="true">
        {Array.from({ length: 64 }, (_, i) => (
          <i key={i} className={i / 64 < call.progress ? "done" : undefined} style={{ height: `${22 + 70 * Math.abs(Math.sin(i * 0.9) * Math.cos(i * 0.23))}%`, animationDelay: `${(i % 16) * 70}ms` }} />
        ))}
      </div>
      <h2>{t(stage === 1 ? "Waiting in the queue" : "Turning speech into text")}</h2>
      <p>{stage === 1
          ? t("The recording is saved. You can close this page, the work continues without it.")
          : t("{time} of {total} is done.", { time: clock(call.progress * call.duration_s), total: clock(call.duration_s) })}</p>
      <ol>
        {STAGES.map((name, i) => (
          <li key={name} className={i < stage ? "done" : i === stage ? "now" : undefined}>
            {t(name)}
          </li>
        ))}
      </ol>
      {call.attempts > 1 && (
        <p>{t("Attempt {n} of 3. Last problem: {error}", { n: call.attempts, error: call.error ?? "" })}</p>
      )}
    </section>
  );
}
