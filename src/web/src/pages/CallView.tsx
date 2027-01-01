import { useEffect, useMemo, useRef, useState } from "react";
import { type ApiError, type CallPage, type Finding, type Me, request, type Segment } from "../api";
import { clock, LANGUAGE, moment, money, plural } from "../format";
import { useData, usePlayer } from "../hooks";
import { Notice, OutcomeTag, PlayIcon } from "../parts/Bits";
import { FindingCard } from "../parts/FindingCard";
import { Transcript } from "../parts/Transcript";
import { Waveform } from "../parts/Waveform";

export function CallView({ id, startAt, me }: { id: string; startAt: string | null; me: Me }) {
  const { data: call, error, reload } = useData<CallPage>(`/calls/${id}`, (c) =>
    c.status === "queued" || c.status === "processing" ? 700 : c.extracting ? 600 : null,
  );
  const ready = call?.status === "completed" && call.transcript !== null;
  const player = usePlayer(ready ? `/api/calls/${id}/audio` : null);
  const [active, setActive] = useState<number | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const jumped = useRef(false);

  const pick = (f: Finding, scroll = false) => {
    setActive(f.finding_id);
    if (f.start_s !== null && f.end_s !== null) player.play(f.start_s, f.end_s);
    if (scroll) document.getElementById(`finding-${f.finding_id}`)?.scrollIntoView({ block: "nearest" });
  };

  // A link from the dashboard opens the call at the quoted second.
  useEffect(() => {
    if (!ready || jumped.current || !startAt) return;
    jumped.current = true;
    const match = call.findings.find((f) => f.finding_id === Number(startAt));
    if (match) pick(match, true);
  });

  const visible = useMemo(() => call?.findings ?? [], [call]);
  if (error && !call) {
    return <Notice tone="bad" action={<a href="#/calls">Back to calls</a>}>{error.message}</Notice>;
  }
  if (!call) return null;

  const canReview = me.permissions.includes("calls.review");
  const locked = call.transcript_check === "required" ? "Check the transcript against the audio first." : null;
  const objections = visible.filter((f) => f.type === "objection");
  const actions = visible.filter((f) => f.type === "action");

  const markChecked = async () => {
    setProblem(null);
    try {
      await request(`/calls/${id}/transcript-check`, { method: "POST", json: { expected_version: call.transcript!.version } });
    } catch (e) {
      setProblem((e as ApiError).message);
    }
    reload();
  };

  const list = (title: string, items: Finding[], empty: string) => (
    <section>
      <h2>
        {title} <span className="count">{items.filter((f) => f.status !== "rejected").length}</span>
      </h2>
      {items.length === 0 ? (
        <p className="muted">{empty}</p>
      ) : (
        <ul>
          {items.map((f) => (
            <FindingCard
              key={`${f.finding_id}-${f.revision}`}
              finding={f}
              canReview={canReview}
              locked={locked}
              active={f.finding_id === active}
              onPlay={() => pick(f)}
              onChanged={reload}
            />
          ))}
        </ul>
      )}
    </section>
  );

  return (
    <>
      <div className="call-head">
        <div>
          <a className="back" href="#/calls">
            All calls
          </a>
          <h1>
            Call for deal {call.deal} <OutcomeTag outcome={call.outcome} />
          </h1>
          <p className="facts">
            <span>{call.representative}</span>
            <span>{moment(call.recorded_at)}</span>
            <span>{LANGUAGE[call.language]}</span>
            <span>{money(call.amount, call.currency)}</span>
            {call.is_synthetic && <span className="chip plain">Synthetic speech, not a real customer</span>}
          </p>
        </div>
      </div>

      {!ready && <Processing call={call} />}

      {ready && (
        <>
          <section className="player" aria-label="Recording">
            <audio {...player.audioProps} />
            <button className="play" onClick={player.toggle} aria-label={player.playing ? "Pause" : "Play the call"}>
              <PlayIcon playing={player.playing} />
            </button>
            <Waveform
              peaks={call.waveform ?? []}
              duration={call.duration_s}
              time={player.time}
              findings={visible}
              active={active}
              onSeek={player.seek}
              onPick={(f) => pick(f, true)}
            />
            <p className="clock">
              {clock(player.time)} <span>/ {clock(call.duration_s)}</span>
            </p>
          </section>

          {problem && <Notice tone="bad">{problem}</Notice>}
          {call.transcript_check === "required" && (
            <Notice
              tone="warn"
              action={
                canReview ? (
                  <button className="primary" onClick={() => void markChecked()}>
                    Transcript matches the audio
                  </button>
                ) : undefined
              }
            >
              <strong>Check the transcript first.</strong> The model makes many mistakes in{" "}
              {call.language === "kk" ? "Kazakh" : "mixed"} speech. Listen, correct the text, then confirm the findings.
            </Notice>
          )}

          <div className="call-body">
            <Transcript
              call={call}
              time={player.time}
              playing={player.playing}
              active={visible.find((f) => f.finding_id === active) ?? null}
              canEdit={canReview}
              onPlay={(s: Segment) => {
                setActive(null);
                player.play(s.start_s, s.end_s);
              }}
              onSaved={reload}
            />
            <aside className="findings" aria-label="Findings" aria-busy={call.extracting}>
              {call.extracting && <p className="chip plain">Looking for findings in the corrected text</p>}
              {list("Objections", objections, "No objection was found. The model can miss one, so listen to unclear places.")}
              {list("Next actions", actions, "No next action was found.")}
            </aside>
          </div>
        </>
      )}
    </>
  );
}

function Processing({ call }: { call: CallPage }) {
  if (call.status === "failed") {
    return (
      <section className="processing failed">
        <h2>This recording could not be processed</h2>
        <p>The worker tried {plural(call.attempts, "time")} and stopped.</p>
        <p className="muted">Reason: {call.error}</p>
      </section>
    );
  }
  const waiting = call.status === "queued";
  return (
    <section className="processing" aria-live="polite">
      <h2>{waiting ? "Waiting in the queue" : "Transcribing the call"}</h2>
      <p>
        {waiting
          ? "The recording is saved. You can close this page, the work continues without it."
          : `${clock(call.progress * call.duration_s)} of ${clock(call.duration_s)} is done.`}
      </p>
      <progress value={waiting ? 0 : call.progress} max={1} aria-label="Transcription progress" />
      <ol>
        <li className="done">Saved</li>
        <li className={waiting ? "now" : "done"}>In the queue</li>
        <li className={waiting ? "" : "now"}>Speech to text</li>
        <li>Findings with evidence</li>
      </ol>
      {call.attempts > 1 && <p className="muted">Attempt {call.attempts} of 3. Last problem: {call.error}</p>}
    </section>
  );
}
