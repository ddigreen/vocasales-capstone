import { type KeyboardEvent, useEffect, useLayoutEffect, useRef, useState } from "react";
import { type Text, t } from "../i18n";

interface Step {
  /** Value of data-hint on the element that the hint explains. A step without its element is skipped. */
  target: string;
  title: Text;
  text: Text;
}

const HINTS: Record<string, Step[]> = {
  calls: [
    { target: "upload", title: "Start here", text: "Upload a recording of a sales call. Choose the deal and the language, and the system does the rest." },
    { target: "call", title: "One row is one call", text: "The picture shows the sound of the call. Orange is an objection of the customer, blue is a next action." },
    { target: "draft", title: "A dashed label is a draft", text: "The system suggested it and nobody has checked it yet. A filled label was reviewed by a person." },
    { target: "search", title: "Search by spoken words", text: "Type a word that was said in a call. You see the sentence, and the recording starts from it." },
  ],
  call: [
    { target: "player", title: "Listen to the call", text: "Press a label to hear that moment. Press the picture to go to any place." },
    { target: "check", title: "Check the text first", text: "In Kazakh and mixed speech the model often makes mistakes, so findings wait until a person checks the text." },
    {
      target: "proof",
      title: "Marked lines are the proof",
      text: "Every finding points to the words of the customer. If a word is wrong, correct it with the pencil. The old version is kept.",
    },
    { target: "finding", title: "The decision is yours", text: "Listen, then confirm, correct or reject. Only reviewed findings reach the dashboard." },
  ],
  dashboard: [
    {
      target: "losses",
      title: "One tile is one lost deal",
      text: "An orange tile has a confirmed reason. A tile with an orange border waits for a review. Press a tile to open the call.",
    },
    { target: "numbers", title: "Numbers from the CRM and the calls", text: "They follow the filters above: period, representative, outcome and language." },
    { target: "reasons", title: "Reasons, compared", text: "Each row shows in how many deals this objection was confirmed. Press a row to see only its quotes." },
    { target: "quote", title: "Hear it yourself", text: "Press play to hear the customer. The link opens the whole call at this second." },
  ],
  deals: [
    {
      target: "import",
      title: "Deals come from the CRM",
      text: "Export a CSV file from the CRM and import it here. If a line is wrong, nothing is imported and you see which line to fix.",
    },
    { target: "deal-call", title: "A call belongs to a deal", text: "Here you see which deals have a call. A deal without a call cannot show its reason." },
    { target: "deal-upload", title: "Add the missing call", text: "This deal has no call yet. Press the button, and the deal is already chosen in the form." },
  ],
  records: [
    { target: "delete", title: "Delete at the request of a person", text: "The audio, the text and the findings disappear. The log keeps only the fact of the deletion." },
    { target: "retention", title: "Automatic deletion", text: "Choose how long recordings are kept. Older ones are deleted without your help." },
  ],
};

const KEY = "vocasales.hints";
const OFF = "off";
const seen = () => (localStorage.getItem(KEY) ?? "").split(" ");
const find = (target: string) => document.querySelector<HTMLElement>(`[data-hint="${target}"]`);
const visible = (target: string) => (find(target)?.getClientRects().length ?? 0) > 0;

/**
 * Hints of one page. They open by themselves on the first visit, and again after "Show hints".
 * `quiet`: the person is already doing something here, so do not interrupt.
 */
export function Hints({ place, asked, quiet }: { place: string; asked: boolean; quiet: boolean }) {
  const [steps, setSteps] = useState<Step[] | null>(null);

  useEffect(() => {
    if (!asked && (quiet || seen().includes(place) || seen().includes(OFF))) return;
    const wanted = HINTS[place] ?? [];
    let tries = 0;
    const timer = window.setInterval(() => {
      // The page loads its data first. After two seconds use the elements that are there.
      const ready = wanted.filter((s) => visible(s.target));
      tries += 1;
      if (ready.length === 0 || document.querySelector("dialog[open]") || (ready.length < wanted.length && tries < 10)) return;
      window.clearInterval(timer);
      setSteps(ready);
    }, 200);
    return () => window.clearInterval(timer);
    // The component gets a new key for each page and each press of "Show hints".
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  if (!steps) return null;
  const end = (mark: string) => {
    localStorage.setItem(KEY, [...new Set([...seen(), mark])].join(" ").trim());
    setSteps(null);
  };
  return <Walk steps={steps} onDone={() => end(place)} onOff={() => end(OFF)} />;
}

const GAP = 14;

function Walk({ steps, onDone, onOff }: { steps: Step[]; onDone: () => void; onOff: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const spot = useRef<HTMLDivElement>(null);
  const bubble = useRef<HTMLDivElement>(null);
  const [index, setIndex] = useState(0);
  const step = steps[index]!;
  const last = index === steps.length - 1;

  useLayoutEffect(() => dialog.current!.showModal(), []);

  useLayoutEffect(() => {
    const place = () => {
      const target = find(step.target);
      if (!target) return;
      const [wide, high] = [document.documentElement.clientWidth, window.innerHeight];
      const r = target.getBoundingClientRect();
      const [top, bottom] = [Math.max(8, r.top - 8), Math.min(high - 8, r.bottom + 8)];
      const [left, right] = [Math.max(8, r.left - 8), Math.min(wide - 8, r.right + 8)];
      Object.assign(spot.current!.style, { top: `${top}px`, left: `${left}px`, width: `${right - left}px`, height: `${bottom - top}px` });
      const box = bubble.current!;
      const [w, h] = [box.offsetWidth, box.offsetHeight];
      const y = bottom + GAP + h < high ? bottom + GAP : top - GAP - h > 0 ? top - GAP - h : high - h - 16;
      Object.assign(box.style, { top: `${y}px`, left: `${Math.max(16, Math.min(left, wide - w - 16))}px` });
    };
    const target = find(step.target);
    const tall = (target?.offsetHeight ?? 0) > window.innerHeight * 0.5;
    target?.scrollIntoView({ block: tall ? "start" : "center" });
    place();
    bubble.current!.querySelector<HTMLElement>("[data-next]")?.focus();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, true);
    return () => {
      window.removeEventListener("resize", place);
      window.removeEventListener("scroll", place, true);
    };
  }, [step]);

  const keys = (e: KeyboardEvent) => {
    if (e.key === "ArrowRight" && !last) setIndex(index + 1);
    if (e.key === "ArrowLeft" && index > 0) setIndex(index - 1);
  };

  return (
    <dialog ref={dialog} className="hints" onClose={onDone} onKeyDown={keys} aria-labelledby="hint-title" aria-describedby="hint-text">
      <div ref={spot} className="spot" />
      <div ref={bubble} className="hint">
        <div className="hint-head">
          <small>{t("Hint {n} of {total}", { n: index + 1, total: steps.length })}</small>
          <button className="quiet" onClick={onOff}>
            {t("Turn off hints")}
          </button>
        </div>
        <h2 id="hint-title">{t(step.title)}</h2>
        <p id="hint-text">{t(step.text)}</p>
        <div className="buttons">
          {index > 0 && <button onClick={() => setIndex(index - 1)}>{t("Back")}</button>}
          <button className="primary" data-next onClick={() => (last ? onDone() : setIndex(index + 1))}>
            {t(last ? "Done" : "Next")}
          </button>
        </div>
      </div>
    </dialog>
  );
}
