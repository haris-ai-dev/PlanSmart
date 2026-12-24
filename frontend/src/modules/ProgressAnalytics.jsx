import { useState } from "react";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { Button, Card, CardBody, CardHeader, EmptyState, ErrorState, ProgressBar, Spinner, STATUS, StatCard } from "../components/ui.jsx";
import WeeklyChart from "../components/WeeklyChart.jsx";
import FeedbackPanel from "./FeedbackPanel.jsx";
import useAsync from "../hooks/useAsync.js";
import * as analyticsService from "../services/analyticsService.js";
import { addDays, formatDate, toISO } from "../utils/dates";
import { formatMinutes } from "../utils/schedule";

export default function ProgressAnalytics() {
  const [offset, setOffset] = useState(0);
  const weekOf = toISO(addDays(new Date(), offset * 7));
  const { data, loading, error, reload } = useAsync(() => analyticsService.weekly(weekOf), [weekOf]);

  const nav = (
    <div className="mb-6 flex items-center gap-2">
      <Button variant="secondary" size="sm" onClick={() => setOffset(offset - 1)} aria-label="Previous week">
        <ChevronLeft size={16} />
      </Button>
      <span className="min-w-52 text-center text-sm font-medium">
        {data ? `${formatDate(data.week_start, { day: "numeric", month: "short" })} – ${formatDate(data.week_end)}` : "Loading week..."}
      </span>
      <Button variant="secondary" size="sm" onClick={() => setOffset(offset + 1)} aria-label="Next week">
        <ChevronRight size={16} />
      </Button>
      {offset !== 0 && (
        <Button variant="secondary" size="sm" onClick={() => setOffset(0)}>
          This week
        </Button>
      )}
    </div>
  );

  if (loading && !data) return <>{nav}<Spinner label="Loading your progress..." /></>;
  if (error && !data) return <>{nav}<Card><ErrorState message={error} onRetry={reload} /></Card></>;

  const donut = ["completed", "pending", "missed"].map((s) => ({ name: STATUS[s].label, value: data[`${s}_tasks`], color: STATUS[s].color }));
  const chart = data.daily.map((d) => ({ day: d.day, hours: Math.round((d.study_minutes / 60) * 10) / 10, target: Math.round((d.target_minutes / 60) * 10) / 10 }));
  const hasActivity = data.completed_tasks + data.pending_tasks + data.missed_tasks > 0 || data.total_study_minutes > 0;

  return (
    <div className="space-y-6">
      {nav}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Study time" value={formatMinutes(data.total_study_minutes)} hint="Recorded this week" />
        <StatCard label="Completion rate" value={`${data.completion_rate}%`} hint={`${data.pending_tasks} still pending`} />
        <StatCard label="Completed tasks" value={data.completed_tasks} />
        <StatCard label="Missed tasks" value={data.missed_tasks} />
      </div>

      {!hasActivity ? (
        <Card>
          <EmptyState title="No study activity this week" message="Save a study plan or record a Pomodoro session and your progress will appear here." />
        </Card>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader title="Study time" description="Hours studied per day against your daily target" />
              <CardBody>
                <WeeklyChart data={chart} height={280} />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Task status" />
              <CardBody>
                <div className="h-48">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={donut} dataKey="value" nameKey="name" innerRadius={45} outerRadius={75} paddingAngle={2}>
                        {donut.map((d) => (
                          <Cell key={d.name} fill={d.color} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <ul className="mt-2 space-y-1.5 text-sm">
                  {donut.map((d) => (
                    <li key={d.name} className="flex items-center justify-between">
                      <span className="flex items-center gap-2">
                        <span className="h-2.5 w-2.5 rounded-sm" style={{ background: d.color }} />
                        {d.name}
                      </span>
                      <span className="font-medium">{d.value}</span>
                    </li>
                  ))}
                </ul>
              </CardBody>
            </Card>
          </div>

          <Card>
            <CardHeader title="Subject-wise progress" description="Completed tasks and recorded study time per subject" />
            <CardBody className="space-y-4">
              {data.subjects.length === 0 ? (
                <p className="text-sm text-muted">No subject activity this week.</p>
              ) : (
                data.subjects.map((s) => (
                  <div key={s.subject_id}>
                    <div className="mb-1.5 flex justify-between text-sm">
                      <span className="font-medium">{s.subject_name}</span>
                      <span className="text-muted">
                        {s.completed} of {s.total} tasks · {formatMinutes(s.study_minutes)}
                      </span>
                    </div>
                    <ProgressBar value={s.completed} max={s.total} label={`${s.subject_name} progress`} />
                  </div>
                ))
              )}
            </CardBody>
          </Card>
        </>
      )}

      <FeedbackPanel weekOf={weekOf} />
    </div>
  );
}
