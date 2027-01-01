import { type KeyboardEvent, type PointerEvent, useRef } from "react";
import type { Finding } from "../api";
import { clock, label } from "../format";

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
  const width = peaks.length;
  const at = (seconds: number) => `${Math.min(100, (seconds / duration) * 100)}%`;
  const bars = peaks.map((p, i) => `M${i + 0.5} ${50 - Math.max(1, p * 46)}V${50 + Math.max(1, p * 46)}`).join("");
  const placed = findings.filter((f) => f.start_s !== null && f.end_s !== null && f.status !== "rejected");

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

  const pins = (type: Finding["type"]) => (
    <div className={`pins ${type}`}>
      {placed
        .filter((f) => f.type === type)
        .map((f) => (
          <button
            key={f.finding_id}
            className={`pin ${f.finding_id === active ? "active" : ""} ${f.start_s! / duration > 0.8 ? "flip" : ""}`}
            style={{ left: at(f.start_s!) }}
            onClick={() => onPick(f)}
            aria-label={`Play ${label(f.category)} at ${clock(f.start_s!)}`}
          >
            {label(f.category)}
          </button>
        ))}
    </div>
  );

  return (
    <div className="wave">
      {pins("objection")}
      <div
        ref={track}
        className="wave-track"
        role="slider"
        tabIndex={0}
        aria-label="Position in the recording"
        aria-valuemin={0}
        aria-valuemax={Math.round(duration)}
        aria-valuenow={Math.round(time)}
        aria-valuetext={`${clock(time)} of ${clock(duration)}`}
        onKeyDown={keys}
        onPointerDown={(e) => {
          e.currentTarget.setPointerCapture(e.pointerId);
          seekFrom(e);
        }}
        onPointerMove={(e) => e.buttons === 1 && seekFrom(e)}
      >
        {placed.map((f) => (
          <i
            key={f.finding_id}
            className={`span ${f.type} ${f.finding_id === active ? "active" : ""}`}
            style={{ left: at(f.start_s!), width: `calc(${at(f.end_s!)} - ${at(f.start_s!)})` }}
          />
        ))}
        <svg viewBox={`0 0 ${width} 100`} preserveAspectRatio="none" aria-hidden="true">
          <path d={bars} className="bars" />
          <path d={bars} className="bars played" style={{ clipPath: `inset(0 ${100 - (time / duration) * 100}% 0 0)` }} />
        </svg>
        <b className="head" style={{ left: at(time) }} />
      </div>
      {pins("action")}
    </div>
  );
}
