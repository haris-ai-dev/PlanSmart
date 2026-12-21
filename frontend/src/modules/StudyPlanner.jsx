import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Alert, Button, Card, CardBody, CardHeader, EmptyState, Select } from "../components/ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { buildStudyPlan } from "../utils/schedule";
import { daysUntil, formatDate } from "../utils/dates";

export default function StudyPlanner() {
  const { subjects, addTasks, getSubject } = useStudyData();
  const navigate = useNavigate();
  const [selected, setSelected] = useState(() => subjects.map((s) => s.id));
  const [hours, setHours] = useState("3");
  const [priority, setPriority] = useState("exam");
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState(null);

  const toggle = (id) => setSelected((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]));

  const generate = () => {
    if (selected.length === 0) {
      setError("Select at least one subject to include in the plan.");
      return;
    }
    setError(null);
    setPlan(buildStudyPlan({ subjects: subjects.filter((s) => selected.includes(s.id)), hoursPerDay: Number(hours), priority }));
  };

  const save = () => {
    addTasks(plan);
    navigate("/calendar");
  };

  const grouped = plan ? Object.entries(plan.reduce((acc, t) => ({ ...acc, [t.date]: [...(acc[t.date] || []), t] }), {})) : [];

  return (
    <div className="grid gap-6 lg:grid-cols-5">
      <Card className="self-start lg:col-span-2">
        <CardHeader title="Study preferences" description="Choose what the timetable should cover." />
        <CardBody className="space-y-5">
          <fieldset>
            <legend className="mb-2 text-sm font-medium">Subjects and exams</legend>
            {subjects.length === 0 ? (
              <p className="text-sm text-muted">Add subjects first on the Subjects & Exams page.</p>
            ) : (
              <ul className="divide-y divide-line rounded-md border border-line">
                {subjects.map((s) => (
                  <li key={s.id}>
                    <label className="flex cursor-pointer items-center gap-3 px-3 py-2.5">
                      <input type="checkbox" className="h-4 w-4 accent-brand-600" checked={selected.includes(s.id)} onChange={() => toggle(s.id)} />
                      <span className="flex-1 text-sm font-medium">{s.name}</span>
                      <span className="text-xs text-muted">
                        {formatDate(s.examDate, { day: "numeric", month: "short" })} · {daysUntil(s.examDate)} days
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </fieldset>
          <Select id="hours" label="Available study hours per day" value={hours} onChange={(e) => setHours(e.target.value)}>
            {[1, 2, 3, 4, 5, 6].map((h) => (
              <option key={h} value={h}>
                {h} hour{h > 1 ? "s" : ""}
              </option>
            ))}
          </Select>
          <Select id="priority" label="Study priority" value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="exam">Nearest exam first</option>
            <option value="weak">Most weak topics first</option>
            <option value="balanced">Balanced across subjects</option>
          </Select>
          {error && <Alert type="error">{error}</Alert>}
          <Button onClick={generate} disabled={subjects.length === 0} className="w-full">
            Generate study plan
          </Button>
        </CardBody>
      </Card>

      <Card className="lg:col-span-3">
        <CardHeader
          title="Timetable preview"
          description="Next 7 days"
          action={
            plan && (
              <div className="flex gap-2">
                <Button size="sm" variant="secondary" onClick={() => setPlan(null)}>
                  Discard
                </Button>
                <Button size="sm" onClick={save}>
                  Save study plan
                </Button>
              </div>
            )
          }
        />
        {!plan ? (
          <EmptyState title="No plan generated yet" message="Set your preferences and select Generate study plan to preview your timetable." />
        ) : (
          <CardBody className="space-y-5">
            <Alert type="info">This preview is built from your exam dates and weak topics. AI-based optimisation is connected in a later phase.</Alert>
            {grouped.map(([date, sessions]) => (
              <div key={date}>
                <h3 className="mb-2 text-sm font-semibold">{formatDate(date, { weekday: "long", day: "numeric", month: "short" })}</h3>
                <ul className="divide-y divide-line rounded-md border border-line">
                  {sessions.map((t, i) => (
                    <li key={i} className="flex items-center justify-between gap-3 px-3 py-2.5 text-sm">
                      <span>
                        <span className="font-medium">{t.title}</span>
                        <span className="text-muted"> · {getSubject(t.subjectId)?.name}</span>
                      </span>
                      <span className="shrink-0 text-muted">
                        {t.start}–{t.end}
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </CardBody>
        )}
      </Card>
    </div>
  );
}
