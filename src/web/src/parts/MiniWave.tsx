import type { CallRow } from "../api";

const STEP = 4;
const HEIGHT = 44;

/** The outline of a call in the list. Coloured bars are the places where something was found. */
export function MiniWave({ call }: { call: CallRow }) {
  const peaks = call.outline ?? [];
  const typeAt = (seconds: number) =>
    call.marks.find((m) => m.start_s !== null && m.end_s !== null && seconds >= m.start_s && seconds < m.end_s)?.type ?? "";
  return (
    <svg className="mini-wave" viewBox={`0 0 ${Math.max(1, peaks.length) * STEP} ${HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
      {peaks.map((p, i) => {
        const h = Math.max(3, p * HEIGHT);
        return <rect key={i} x={i * STEP} y={(HEIGHT - h) / 2} width={2.4} height={h} rx={1.2} className={typeAt(((i + 0.5) / peaks.length) * call.duration_s)} />;
      })}
    </svg>
  );
}
