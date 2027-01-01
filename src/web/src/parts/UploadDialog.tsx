import { type FormEvent, useEffect, useRef, useState } from "react";
import { type ApiError, type Deal, request } from "../api";
import { LANGUAGE, money, OUTCOME } from "../format";
import { useData } from "../hooks";
import { Notice } from "./Bits";

const localNow = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export function UploadDialog({ onClose, onDone }: { onClose: () => void; onDone: (callId: string) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { data: deals } = useData<Deal[]>("/deals");
  const [file, setFile] = useState<File | null>(null);
  const [recordingId, setRecordingId] = useState("");
  const [consent, setConsent] = useState(false);
  const [over, setOver] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  useEffect(() => {
    dialog.current?.showModal();
  }, []);

  const choose = (chosen: File | undefined) => {
    if (!chosen) return;
    setFile(chosen);
    setError(null);
    setRecordingId(chosen.name.replace(/\.[^.]+$/, ""));
  };

  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    if (!file) return;
    const form = new FormData(e.currentTarget);
    form.set("file", file);
    form.set("recorded_at", new Date(String(form.get("recorded_at"))).toISOString());
    if (!consent) form.set("consent_ref", "");
    setBusy(true);
    setError(null);
    try {
      const result = await request<{ call_id: string }>("/calls", { method: "POST", form });
      onDone(result.call_id);
    } catch (e) {
      setError(e as ApiError);
      setBusy(false);
    }
  };

  return (
    <dialog ref={dialog} className="upload" onClose={onClose} aria-labelledby="upload-title">
      <form onSubmit={(e) => void submit(e)}>
        <h2 id="upload-title">Upload a call</h2>
        <label
          className={`drop ${over ? "over" : ""} ${file ? "filled" : ""}`}
          onDragOver={(e) => {
            e.preventDefault();
            setOver(true);
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault();
            setOver(false);
            choose(e.dataTransfer.files[0]);
          }}
        >
          <input type="file" accept=".wav,.mp3,audio/wav,audio/mpeg" onChange={(e) => choose(e.target.files?.[0])} />
          {file ? (
            <>
              <strong>{file.name}</strong>
              <span>{(file.size / 1024 / 1024).toFixed(1)} MB. Click to choose another file.</span>
            </>
          ) : (
            <>
              <strong>Choose a recording or drop it here</strong>
              <span>WAV or MP3, up to 50 MB and 30 minutes</span>
            </>
          )}
        </label>

        <label>
          Deal
          <select name="deal_id" required defaultValue="">
            <option value="" disabled>
              {deals ? "Choose the deal this call belongs to" : "Loading deals"}
            </option>
            {deals?.map((d) => (
              <option key={d.deal_id} value={d.source_key}>
                {d.source_key}, {OUTCOME[d.outcome].toLowerCase()}, {money(d.amount, d.currency)}
              </option>
            ))}
          </select>
        </label>

        <fieldset>
          <legend>Spoken language</legend>
          <div className="choices">
            {(["ru", "kk", "mixed"] as const).map((code) => (
              <label key={code}>
                <input type="radio" name="language" value={code} required /> {LANGUAGE[code]}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="two">
          <label>
            Recording ID
            <input name="recording_id" value={recordingId} onChange={(e) => setRecordingId(e.target.value)} required maxLength={100} />
          </label>
          <label>
            Date and time of the call
            <input name="recorded_at" type="datetime-local" required max={localNow()} defaultValue={localNow()} />
          </label>
        </div>

        <fieldset>
          <legend>Consent</legend>
          <label className="check">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} required />
            Every speaker agreed to the recording and its analysis
          </label>
          <label>
            Where the consent is kept
            <input name="consent_ref" placeholder="For example: consent form 14, 20 Dec 2026" required />
          </label>
          <label className="check">
            <input type="checkbox" name="is_synthetic" value="true" />
            This is synthetic speech or a role-play, not a real customer
          </label>
        </fieldset>

        {error && <Notice tone="bad">{error.message}</Notice>}
        <div className="buttons">
          <button type="button" onClick={() => dialog.current?.close()}>
            Cancel
          </button>
          <button className="primary" disabled={busy || !file}>
            {busy ? "Uploading" : "Upload"}
          </button>
        </div>
      </form>
    </dialog>
  );
}
