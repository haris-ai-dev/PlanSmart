import { useEffect, useRef, useState } from "react";

/** Pomodoro countdown. `onFocusComplete(minutes)` fires once each time a focus session finishes. */
export default function usePomodoro(focusMin, breakMin, onFocusComplete) {
  const [mode, setMode] = useState("focus");
  const [running, setRunning] = useState(false);
  const [notice, setNotice] = useState(null);
  const total = (mode === "focus" ? focusMin : breakMin) * 60;
  const [remaining, setRemaining] = useState(total);
  const callback = useRef(onFocusComplete);
  callback.current = onFocusComplete;

  useEffect(() => {
    if (!running) setRemaining(total);
  }, [total]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => setRemaining((r) => r - 1), 1000);
    return () => clearInterval(id);
  }, [running]);

  useEffect(() => {
    if (running && remaining <= 0) {
      setRunning(false);
      if (mode === "focus") {
        setNotice("Focus session complete. Take a break.");
        setMode("break");
        callback.current?.(focusMin);
      } else {
        setNotice("Break is over. Start your next focus session.");
        setMode("focus");
      }
    }
  }, [remaining, running, mode, focusMin]);

  return {
    mode,
    running,
    remaining: Math.max(remaining, 0),
    total,
    notice,
    start: () => {
      setNotice(null);
      setRunning(true);
    },
    pause: () => setRunning(false),
    reset: () => {
      setRunning(false);
      setNotice(null);
      setRemaining(total);
    },
  };
}
