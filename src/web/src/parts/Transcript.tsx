import { Pencil } from "lucide-react";
import { useEffect, useState } from "react";
import { type ApiError, type CallPage, type Finding, request, type Segment } from "../api";
import { clock, tenths } from "../format";
import { count, t } from "../i18n";
import { Notice } from "./Bits";

interface Props {
  call: CallPage;
  time: number;
  playing: boolean;
  active: Finding | null;
  canEdit: boolean;
  onPlay: (segment: Segment) => void;
  onSaved: () => void;
}

export function Transcript({ call, time, playing, active, canEdit, onPlay, onSaved }: Props) {
  const transcript = call.transcript!;
  const [version, setVersion] = useState(transcript.version);
  const [old, setOld] = useState<Segment[] | null>(null);
  const [drafts, setDrafts] = useState<Record<number, string>>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setVersion(transcript.version);
    setOld(null);
  }, [transcript.version]);

  const show = async (wanted: number) => {
    setVersion(wanted);
    setError(null);
    if (wanted === transcript.version) return setOld(null);
    try {
      setOld((await request<{ segments: Segment[] }>(`/calls/${call.call_id}/transcripts/${wanted}`)).segments);
    } catch (e) {
      setError((e as ApiError).text);
    }
  };

  const changed = transcript.segments.filter((s) => drafts[s.idx] !== undefined && drafts[s.idx]!.trim() !== s.text);
  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await request(`/calls/${call.call_id}/transcripts`, {
        method: "POST",
        json: { expected_version: transcript.version, segments: changed.map((s) => ({ idx: s.idx, text: drafts[s.idx] })) },
      });
      setDrafts({});
      onSaved();
    } catch (e) {
      setError((e as ApiError).text);
    }
    setBusy(false);
  };

  // A segment is marked when a finding that was not rejected points to it.
  const marks = new Map<number, Finding["type"]>();
  for (const f of call.findings) {
    if (f.status === "rejected") continue;
    for (const i of f.segments ?? []) if (marks.get(i) !== "objection") marks.set(i, f.type);
  }
  const reading = old ?? transcript.segments;
  const latest = old === null;
  const proof = reading.findIndex((s) => marks.has(s.idx));

  return (
    <section className="transcript" aria-label={t("Transcript")}>
      <div className="transcript-head">
        <h2>{t("Transcript")}</h2>
        {call.versions.length > 1 && (
          <select aria-label={t("Transcript version")} value={version} onChange={(e) => void show(Number(e.target.value))}>
            {call.versions.map((v) => (
              <option key={v.version} value={v.version}>
                {t("Version {n}, {author}", { n: v.version, author: v.author ?? t("Speech Worker") })}
              </option>
            ))}
          </select>
        )}
      </div>
      {!latest && <p className="muted">{t("You are reading an older version. Findings belong to the newest one.")}</p>}
      {error && <Notice tone="bad">{error}</Notice>}
      <ol>
        {reading.map((s, i) => {
          const editing = latest && drafts[s.idx] !== undefined;
          const spoken = playing && time >= s.start_s && time < s.end_s;
          const mark = latest ? marks.get(s.idx) : undefined;
          const cited = latest && active?.segments?.includes(s.idx);
          return (
            <li key={s.segment_id} data-hint={i === proof ? "proof" : undefined} className={[mark, spoken && "spoken", cited && "cited"].filter(Boolean).join(" ")}>
              <button className="time" onClick={() => onPlay(s)} aria-label={t("Play from {time}", { time: clock(s.start_s) })}>
                {clock(s.start_s)}
              </button>
              {editing ? (
                <textarea
                  autoFocus
                  rows={Math.max(2, Math.ceil(s.text.length / 52))}
                  aria-label={t("Text at {time}", { time: clock(s.start_s) })}
                  value={drafts[s.idx]}
                  onChange={(e) => setDrafts({ ...drafts, [s.idx]: e.target.value })}
                />
              ) : (
                <p>
                  {mark ? <mark>{s.text}</mark> : s.text}
                  {s.edited && <small> {t("corrected by a person")}</small>}
                </p>
              )}
              {canEdit && latest && !editing && (
                <button
                  className="icon edit"
                  onClick={() => setDrafts({ ...drafts, [s.idx]: s.text })}
                  aria-label={t("Correct the text at {time}", { time: clock(s.start_s) })}
                  title={t("Correct the text")}
                >
                  <Pencil size={16} aria-hidden="true" />
                </button>
              )}
            </li>
          );
        })}
      </ol>
      <p className="source">
        {t("Written by {model} in {n} s.", { model: transcript.model_name, n: tenths(transcript.processing_s) })}
      </p>
      {latest && Object.keys(drafts).length > 0 && (
        <div className="save-bar">
          <span>{changed.length ? t("{segments} changed", { segments: count(changed.length, "segment") }) : t("Nothing changed yet")}</span>
          <button onClick={() => setDrafts({})}>{t("Discard")}</button>
          <button className="primary" disabled={busy || changed.length === 0} onClick={() => void save()}>
            {t("Save as version {n}", { n: transcript.version + 1 })}
          </button>
        </div>
      )}
    </section>
  );
}
