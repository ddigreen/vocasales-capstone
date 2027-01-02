import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, request } from "./api";

/** Loads data and repeats while `every(data)` returns a number of milliseconds. */
export function useData<T>(path: string | null, every?: (data: T) => number | null) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);
  const interval = useRef(every);
  interval.current = every;

  useEffect(() => {
    if (!path) return;
    let active = true;
    let timer: number | undefined;
    const load = async () => {
      let next: number | null = null;
      try {
        const fresh = await request<T>(path);
        if (!active) return;
        setData(fresh);
        setError(null);
        next = interval.current?.(fresh) ?? null;
      } catch (e) {
        if (!active) return;
        setError(e as ApiError);
        next = interval.current ? 5000 : null;
      }
      if (next !== null) timer = window.setTimeout(load, next);
    };
    load();
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [path, tick]);

  return { data, error, reload: useCallback(() => setTick((t) => t + 1), []) };
}

export interface Route {
  page: string;
  id: string | null;
  query: URLSearchParams;
}

function readRoute(): Route {
  const [path = "", query = ""] = window.location.hash.replace(/^#\/?/, "").split("?");
  const [page = "", id] = path.split("/");
  return { page, id: id ?? null, query: new URLSearchParams(query) };
}

export function useRoute(): Route {
  const [route, setRoute] = useState(readRoute);
  useEffect(() => {
    const update = () => {
      setRoute(readRoute());
      window.scrollTo(0, 0);
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  return route;
}

export const go = (hash: string) => {
  window.location.hash = hash;
};

/** One audio element that can play a whole recording or stop at the end of a fragment. */
export function usePlayer(src: string | null) {
  const ref = useRef<HTMLAudioElement>(null);
  const stopAt = useRef<number | null>(null);
  const pending = useRef<{ from: number; to?: number } | null>(null);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [rate, setRate] = useState(1);

  useEffect(() => {
    if (ref.current) ref.current.playbackRate = rate;
  }, [rate, playing]);

  useEffect(() => {
    if (!playing) return;
    let frame = 0;
    const step = () => {
      const audio = ref.current;
      if (audio) {
        setTime(audio.currentTime);
        if (stopAt.current !== null && audio.currentTime >= stopAt.current) {
          stopAt.current = null;
          audio.pause();
        }
      }
      frame = requestAnimationFrame(step);
    };
    frame = requestAnimationFrame(step);
    return () => cancelAnimationFrame(frame);
  }, [playing]);

  const play = useCallback((from?: number, to?: number) => {
    const audio = ref.current;
    if (!audio) return;
    if (audio.readyState < 1) {
      // The position can be set only after the browser knows the length of the recording.
      pending.current = { from: from ?? 0, to };
      audio.load();
      return;
    }
    stopAt.current = to ?? null;
    if (from !== undefined) audio.currentTime = from;
    setTime(audio.currentTime);
    void audio.play().catch(() => setPlaying(false));
  }, []);

  const seek = useCallback((to: number) => {
    const audio = ref.current;
    if (!audio) return;
    stopAt.current = null;
    audio.currentTime = Math.max(0, Math.min(to, audio.duration || to));
    setTime(audio.currentTime);
  }, []);

  const toggle = useCallback(() => {
    const audio = ref.current;
    if (!audio) return;
    if (audio.paused) {
      stopAt.current = null;
      void audio.play().catch(() => setPlaying(false));
    } else audio.pause();
  }, []);

  const audioProps = {
    ref,
    src: src ?? undefined,
    preload: "metadata" as const,
    onPlay: () => setPlaying(true),
    onPause: () => setPlaying(false),
    onEnded: () => setPlaying(false),
    onLoadedMetadata: () => {
      const wanted = pending.current;
      pending.current = null;
      if (wanted) play(wanted.from, wanted.to);
    },
  };
  return { time, playing, rate, setRate, play, seek, toggle, audioProps };
}
