import { useEffect, useState } from "react";

export default function usePomodoro(focusMin, breakMin) {
  const [mode, setMode] = useState("focus");
  const [running, setRunning] = useState(false);
  const [completed, setCompleted] = useState(0);
  const [notice, setNotice] = useState(null);
  const total = (mode === "focus" ? focusMin : breakMin) * 60;
  const [remaining, setRemaining] = useState(total);

  // Re-sync the display when durations or mode change while idle.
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
        setCompleted((c) => c + 1);
        setNotice("Focus session complete. Take a break.");
        setMode("break");
      } else {
        setNotice("Break is over. Start your next focus session.");
        setMode("focus");
      }
    }
  }, [remaining, running, mode]);

  return {
    mode,
    running,
    remaining: Math.max(remaining, 0),
    total,
    completed,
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
