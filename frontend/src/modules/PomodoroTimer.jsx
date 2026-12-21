import { useState } from "react";
import { Pause, Play, RotateCcw } from "lucide-react";
import { Alert, Button, Card, CardBody, CardHeader, Input, Select } from "../components/ui.jsx";
import usePomodoro from "../hooks/usePomodoro";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { todayISO } from "../utils/dates";

const fmt = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
const clamp = (v, min, max) => Math.min(max, Math.max(min, Number(v) || min));

export default function PomodoroTimer() {
  const { tasks, getSubject } = useStudyData();
  const [focusMin, setFocusMin] = useState(25);
  const [breakMin, setBreakMin] = useState(5);
  const [taskId, setTaskId] = useState("");
  const timer = usePomodoro(focusMin, breakMin);

  const todays = tasks.filter((t) => t.date === todayISO() && t.status !== "completed");
  const current = todays.find((t) => String(t.id) === taskId);
  const R = 96;
  const C = 2 * Math.PI * R;
  const progress = 1 - timer.remaining / timer.total;
  const isFocus = timer.mode === "focus";
  const status = timer.running ? (isFocus ? "Focus session in progress" : "Break in progress") : timer.remaining === timer.total ? "Ready to start" : "Paused";

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="lg:col-span-2">
        <CardHeader title={isFocus ? "Focus session" : "Break"} description={status} />
        <CardBody className="flex flex-col items-center py-8">
          <div className="relative h-64 w-64">
            <svg viewBox="0 0 224 224" className="h-full w-full -rotate-90" role="img" aria-label={`${fmt(timer.remaining)} remaining`}>
              <circle cx="112" cy="112" r={R} fill="none" stroke="#e5e9ee" strokeWidth="10" />
              <circle
                cx="112"
                cy="112"
                r={R}
                fill="none"
                stroke={isFocus ? "#0f6b63" : "#3b5b8c"}
                strokeWidth="10"
                strokeLinecap="round"
                strokeDasharray={C}
                strokeDashoffset={C * (1 - progress)}
                style={{ transition: "stroke-dashoffset 1s linear" }}
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-5xl font-semibold tabular-nums" aria-live="off">
                {fmt(timer.remaining)}
              </span>
              <span className="mt-1 text-sm text-muted">{isFocus ? "Focus" : "Break"}</span>
            </div>
          </div>
          <div className="mt-6 flex gap-3">
            {timer.running ? (
              <Button onClick={timer.pause}>
                <Pause size={16} /> Pause
              </Button>
            ) : (
              <Button onClick={timer.start}>
                <Play size={16} /> {timer.remaining < timer.total ? "Resume" : "Start"}
              </Button>
            )}
            <Button variant="secondary" onClick={timer.reset}>
              <RotateCcw size={16} /> Reset
            </Button>
          </div>
          {timer.notice && (
            <div className="mt-6 w-full max-w-md">
              <Alert type="success">{timer.notice}</Alert>
            </div>
          )}
        </CardBody>
      </Card>

      <div className="space-y-6">
        <Card>
          <CardHeader title="Current task" />
          <CardBody className="space-y-3">
            <Select id="task" label="Task to focus on" value={taskId} onChange={(e) => setTaskId(e.target.value)}>
              <option value="">No task selected</option>
              {todays.map((t) => (
                <option key={t.id} value={t.id}>
                  {t.title}
                </option>
              ))}
            </Select>
            {current && (
              <p className="text-sm text-muted">
                {getSubject(current.subjectId)?.name} · {current.start}–{current.end}
              </p>
            )}
            {todays.length === 0 && <p className="text-sm text-muted">No open tasks today. You can still run a free session.</p>}
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Durations" />
          <CardBody className="space-y-4">
            <Input id="focus" type="number" label="Study duration (minutes)" min="5" max="90" value={focusMin} disabled={timer.running} onChange={(e) => setFocusMin(clamp(e.target.value, 5, 90))} />
            <Input id="break" type="number" label="Break duration (minutes)" min="1" max="30" value={breakMin} disabled={timer.running} onChange={(e) => setBreakMin(clamp(e.target.value, 1, 30))} />
          </CardBody>
        </Card>
        <Card className="px-5 py-4">
          <p className="text-sm text-muted">Focus sessions completed</p>
          <p className="mt-1 text-2xl font-semibold">{timer.completed}</p>
        </Card>
      </div>
    </div>
  );
}
