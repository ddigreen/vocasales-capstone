import { FileAudio, Upload, X } from "lucide-react";
import { type FormEvent, useEffect, useRef, useState } from "react";
import { type ApiError, type Deal, request } from "../api";
import { LANGUAGE, money, OUTCOME, tenths } from "../format";
import { useData } from "../hooks";
import { t } from "../i18n";
import { Notice } from "./Bits";
import { Tip } from "./Tip";

const localNow = () => new Date(Date.now() - new Date().getTimezoneOffset() * 60000).toISOString().slice(0, 16);

/** What is already known when the form opens: a dropped file or the deal of a table row. */
export interface UploadStart {
  file?: File;
  deal?: string;
}

const nameOf = (file: File | undefined) => file?.name.replace(/\.[^.]+$/, "") ?? "";

export function UploadDialog({ start, onClose, onDone }: { start: UploadStart; onClose: () => void; onDone: (callId: string) => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const { data: deals } = useData<Deal[]>("/deals");
  const [file, setFile] = useState<File | null>(start.file ?? null);
  const [recordingId, setRecordingId] = useState(nameOf(start.file));
  const [deal, setDeal] = useState(start.deal ?? "");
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
    setRecordingId(nameOf(chosen));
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
        <div className="title-row">
          <h2 id="upload-title">{t("Upload a call")}</h2>
          <button type="button" className="icon" onClick={() => dialog.current?.close()} aria-label={t("Close")} title={t("Close")}>
            <X size={20} aria-hidden="true" />
          </button>
        </div>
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
          {file ? <FileAudio size={28} aria-hidden="true" /> : <Upload size={28} aria-hidden="true" />}
          {file ? (
            <>
              <strong>{file.name}</strong>
              <span>{t("{size} MB. Press to choose another file.", { size: tenths(file.size / 1024 / 1024) })}</span>
            </>
          ) : (
            <>
              <strong>{t("Choose a recording or drop it here")}</strong>
              <span>{t("WAV or MP3, up to 50 MB and 30 minutes")}</span>
            </>
          )}
        </label>

        <label>
          {t("Deal")}
          <select name="deal_id" required value={deals ? deal : ""} onChange={(e) => setDeal(e.target.value)}>
            <option value="" disabled>
              {t(deals ? "Choose the deal this call belongs to" : "Loading deals")}
            </option>
            {deals?.map((d) => (
              <option key={d.deal_id} value={d.source_key}>
                {d.source_key}, {t(OUTCOME[d.outcome]).toLowerCase()}, {money(d.amount, d.currency)}
              </option>
            ))}
          </select>
        </label>

        <fieldset>
          <legend>{t("Spoken language")}</legend>
          <div className="choices">
            {(["ru", "kk", "mixed"] as const).map((code) => (
              <label key={code}>
                <input type="radio" name="language" value={code} required /> {t(LANGUAGE[code])}
              </label>
            ))}
          </div>
        </fieldset>

        <div className="two">
          <label htmlFor="recording-id">
            <span>
              {t("Recording ID")}{" "}
              <Tip>{t("The name of the recording in your phone system. It stops the same call from being uploaded twice.")}</Tip>
            </span>
            <input id="recording-id" name="recording_id" value={recordingId} onChange={(e) => setRecordingId(e.target.value)} required maxLength={100} />
          </label>
          <label>
            {t("Date and time of the call")}
            <input name="recorded_at" type="datetime-local" required max={localNow()} defaultValue={localNow()} />
          </label>
        </div>

        <fieldset>
          <legend>
            {t("Consent")} <Tip>{t("A call without a consent record is not accepted.")}</Tip>
          </legend>
          <label className="check">
            <input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)} required />
            {t("Every speaker agreed to the recording and its analysis")}
          </label>
          <label>
            {t("Where the consent is kept")}
            <input name="consent_ref" placeholder={t("For example: consent form 14, 20 Dec 2026")} required />
          </label>
          <label className="check">
            <input type="checkbox" name="is_synthetic" value="true" />
            {t("This is synthetic speech or a role-play, not a real customer")}
          </label>
        </fieldset>

        {error && <Notice tone="bad">{error.text}</Notice>}
        <div className="buttons">
          <button type="button" onClick={() => dialog.current?.close()}>
            {t("Cancel")}
          </button>
          <button className="primary" disabled={busy || !file}>
            {t(busy ? "Uploading" : "Upload")}
          </button>
        </div>
      </form>
    </dialog>
  );
}
