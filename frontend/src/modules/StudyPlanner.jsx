import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Alert, Badge, Button, Card, CardBody, CardHeader, EmptyState, Select } from "../components/ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { useToast } from "../components/Toast.jsx";
import * as planService from "../services/planService.js";
import { getErrorCode, getErrorMessage } from "../services/errors.js";
import { plannedToApi } from "../utils/mappers.js";
import { daysUntil, formatDate } from "../utils/dates";

const PRIORITY_CLS = { high: "bg-red-50 text-danger", medium: "bg-amber-50 text-amber-800", low: "bg-canvas text-muted" };

export default function StudyPlanner() {
  const { subjects, refresh } = useStudyData();
  const navigate = useNavigate();
  const notify = useToast();
  const [selected, setSelected] = useState(() => subjects.map((s) => s.id));
  const [hours, setHours] = useState("3");
  const [days, setDays] = useState("7");
  const [priority, setPriority] = useState("exam");
  const [useAi, setUseAi] = useState(true);
  const [plan, setPlan] = useState(null);
  const [error, setError] = useState(null);
  const [generating, setGenerating] = useState(false);
  const [saving, setSaving] = useState(false);

  const toggle = (id) => setSelected((l) => (l.includes(id) ? l.filter((x) => x !== id) : [...l, id]));

  const generate = async () => {
    if (generating) return;
    if (selected.length === 0) {
      setError("Select at least one subject to include in the plan.");
      return;
    }
    setError(null);
    setPlan(null);
    setGenerating(true);
    try {
      setPlan(
        await planService.generatePlan({
          subject_ids: selected,
          hours_per_day: Number(hours),
          days: Number(days),
          priority,
          use_ai: useAi,
        })
      );
    } catch (err) {
      setError(getErrorMessage(err, "The study plan could not be generated."));
    } finally {
      setGenerating(false);
    }
  };

  const save = async () => {
    if (saving || !plan) return;
    setSaving(true);
    setError(null);
    try {
      const res = await planService.savePlan(plan.sessions.map(plannedToApi));
      await refresh();
      notify("success", `${res.saved} study sessions saved to your calendar.`);
      navigate("/calendar");
    } catch (err) {
      setError(getErrorMessage(err, "The study plan could not be saved."));
      if (getErrorCode(err) === "SCHEDULE_CONFLICT") setPlan(null);
    } finally {
      setSaving(false);
    }
  };

  const grouped = plan
    ? Object.entries(plan.sessions.reduce((acc, t) => ({ ...acc, [t.session_date]: [...(acc[t.session_date] || []), t] }), {}))
    : [];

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
                        {s.examDate ? `${formatDate(s.examDate, { day: "numeric", month: "short" })} · ${daysUntil(s.examDate)} days` : "No exam date"}
                      </span>
                    </label>
                  </li>
                ))}
              </ul>
            )}
          </fieldset>
          <div className="grid grid-cols-2 gap-4">
            <Select id="hours" label="Study hours per day" value={hours} onChange={(e) => setHours(e.target.value)}>
              {[1, 2, 3, 4, 5, 6].map((h) => (
                <option key={h} value={h}>
                  {h} hour{h > 1 ? "s" : ""}
                </option>
              ))}
            </Select>
            <Select id="days" label="Plan length" value={days} onChange={(e) => setDays(e.target.value)}>
              {[3, 7, 14].map((d) => (
                <option key={d} value={d}>
                  {d} days
                </option>
              ))}
            </Select>
          </div>
          <Select id="priority" label="Study priority" value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="exam">Nearest exam first</option>
            <option value="weak">Most weak topics first</option>
            <option value="balanced">Balanced across subjects</option>
          </Select>
          <label className="flex items-start gap-2 text-sm text-muted">
            <input type="checkbox" className="mt-0.5 h-4 w-4 accent-brand-600" checked={!useAi} onChange={(e) => setUseAi(!e.target.checked)} />
            Use the basic planner instead of AI (use this if the AI service is unavailable)
          </label>
          {error && <Alert type="error">{error}</Alert>}
          <Button onClick={generate} loading={generating} disabled={subjects.length === 0} className="w-full">
            {generating ? (useAi ? "Generating with AI..." : "Generating...") : error && !plan ? "Try again" : "Generate study plan"}
          </Button>
        </CardBody>
      </Card>

      <Card className="lg:col-span-3">
        <CardHeader
          title="Timetable preview"
          description={plan ? `${plan.sessions.length} sessions · ${plan.total_hours} hours` : `Next ${days} days`}
          action={
            plan && (
              <div className="flex gap-2">
                <Button size="sm" variant="secondary" disabled={saving} onClick={() => setPlan(null)}>
                  Discard
                </Button>
                <Button size="sm" loading={saving} onClick={save}>
                  Save study plan
                </Button>
              </div>
            )
          }
        />
        {generating ? (
          <EmptyState title="Creating your timetable" message="The AI is building a plan from your subjects, exam dates and weak topics. This can take up to a minute." />
        ) : !plan ? (
          <EmptyState title="No plan generated yet" message="Set your preferences and select Generate study plan. Nothing is saved until you approve the plan." />
        ) : (
          <CardBody className="space-y-5">
            <Alert type="info">
              {plan.generator === "ai" ? `Generated by AI (${plan.provider}). ` : "Generated by the basic planner. "}
              Review the sessions, then select Save study plan to add them to your calendar.
              {plan.notes && ` ${plan.notes}`}
            </Alert>
            {plan.warnings.map((w) => (
              <Alert key={w} type="info">{w}</Alert>
            ))}
            {grouped.map(([date, sessions]) => (
              <div key={date}>
                <h3 className="mb-2 text-sm font-semibold">{formatDate(date, { weekday: "long", day: "numeric", month: "short" })}</h3>
                <ul className="divide-y divide-line rounded-md border border-line">
                  {sessions.map((t, i) => (
                    <li key={i} className="flex items-center justify-between gap-3 px-3 py-2.5 text-sm">
                      <span className="min-w-0">
                        <span className="font-medium">{t.topic}</span>
                        <span className="text-muted"> · {t.subject_name}</span>
                        {t.break_after_minutes > 0 && <span className="block text-xs text-muted">{t.break_after_minutes} min break after</span>}
                      </span>
                      <span className="flex shrink-0 items-center gap-2">
                        {t.priority && <span className={`rounded px-2 py-0.5 text-xs font-medium capitalize ${PRIORITY_CLS[t.priority]}`}>{t.priority}</span>}
                        <span className="text-muted">
                          {t.start_time.slice(0, 5)}–{t.end_time.slice(0, 5)}
                        </span>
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
