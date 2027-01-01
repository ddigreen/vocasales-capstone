import { type KeyboardEvent, type PointerEvent, useLayoutEffect, useMemo, useRef, useState } from "react";
import type { Finding } from "../api";
import { clock, label } from "../format";
import { t } from "../i18n";
import { CategoryIcon } from "./Bits";

const STEP = 5; // one bar and one gap, px
const HEIGHT = 112;

interface Props {
  peaks: number[];
  duration: number;
  time: number;
  findings: Finding[];
  active: number | null;
  onSeek: (time: number) => void;
  onPick: (finding: Finding) => void;
}

/** The whole call in one picture: loudness, playback position and the places where something was found. */
export function Waveform({ peaks, duration, time, findings, active, onSeek, onPick }: Props) {
  const track = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(0);
  useLayoutEffect(() => {
    const box = track.current!;
    const observer = new ResizeObserver(() => setWidth(box.clientWidth));
    observer.observe(box);
    return () => observer.disconnect();
  }, []);

  const placed = useMemo(
    () => findings.filter((f) => f.start_s !== null && f.end_s !== null && f.status !== "rejected").sort((a, b) => a.start_s! - b.start_s!),
    [findings],
  );
  const bars = useMemo(() => {
    const count = Math.floor(width / STEP);
    return Array.from({ length: count }, (_, i) => {
      const from = Math.floor((i * peaks.length) / count);
      const to = Math.max(from + 1, Math.floor(((i + 1) * peaks.length) / count));
      const h = Math.max(4, Math.max(0, ...peaks.slice(from, to)) * HEIGHT);
      const second = ((i + 0.5) / count) * duration;
      const type = placed.find((f) => second >= f.start_s! && second < f.end_s!)?.type;
      return <rect key={i} x={i * STEP} y={(HEIGHT - h) / 2} width={3} height={h} rx={1.5} className={type} />;
    });
  }, [width, peaks, duration, placed]);

  const at = (seconds: number) => `${Math.min(100, (seconds / duration) * 100)}%`;
  const seekFrom = (e: PointerEvent) => {
    const box = track.current!.getBoundingClientRect();
    onSeek(((e.clientX - box.left) / box.width) * duration);
  };
  const keys = (e: KeyboardEvent) => {
    const step = { ArrowLeft: -2, ArrowRight: 2, PageDown: -10, PageUp: 10 }[e.key];
    if (step) {
      e.preventDefault();
      onSeek(time + step);
    }
  };

  const pins = (type: Finding["type"]) => {
    const row = placed.filter((f) => f.type === type);
    const x = (f: Finding) => (f.start_s! / duration) * width;
    const room = (f: Finding) => label(f.category).length * 8 + 44;
    return (
      <div className={`pins ${type}`}>
        {row.map((f, i) => {
          const next = row[i + 1];
          const short = next !== undefined && x(f) + room(f) > x(next); // no room for the words before the next pin
          const flip = x(f) + (short ? 32 : room(f)) > width;
          return (
            <button
              key={f.finding_id}
              className={`pin ${f.finding_id === active ? "active" : ""} ${flip ? "flip" : ""}`}
              style={{ left: at(f.start_s!) }}
              onClick={() => onPick(f)}
              aria-label={t("Play {what} at {time}", { what: label(f.category), time: clock(f.start_s!) })}
              title={label(f.category)}
            >
              <CategoryIcon category={f.category} size={14} />
              {!short && label(f.category)}
            </button>
          );
        })}
      </div>
    );
  };
  const current = placed.find((f) => f.finding_id === active);

  return (
    <div className="wave">
      {pins("objection")}
      <div
        ref={track}
        className="wave-track"
        role="slider"
        tabIndex={0}
        aria-label={t("Position in the recording")}
        aria-valuemin={0}
        aria-valuemax={Math.round(duration)}
        aria-valuenow={Math.round(time)}
        aria-valuetext={t("{time} of {total}", { time: clock(time), total: clock(duration) })}
        onKeyDown={keys}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          seekFrom(e);
        }}
        onPointerMove={(e) => e.buttons === 1 && seekFrom(e)}
      >
        {current && <i className={`band ${current.type}`} style={{ left: at(current.start_s!), width: `calc(${at(current.end_s!)} - ${at(current.start_s!)})` }} />}
        <svg width={width} height={HEIGHT} aria-hidden="true">
          {bars}
        </svg>
        <svg width={width} height={HEIGHT} aria-hidden="true" className="played" style={{ clipPath: `inset(0 ${100 - (time / duration) * 100}% 0 0)` }}>
          {bars}
        </svg>
        <b className="head" style={{ left: at(time) }} />
      </div>
      {pins("action")}
    </div>
  );
}
