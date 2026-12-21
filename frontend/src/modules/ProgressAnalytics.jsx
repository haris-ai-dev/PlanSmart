import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { Card, CardBody, CardHeader, ProgressBar, STATUS, StatCard } from "../components/ui.jsx";
import WeeklyChart from "../components/WeeklyChart.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { weeklyStudy } from "../data/seed";
import { hoursOf } from "../utils/schedule";
import { todayISO } from "../utils/dates";

export default function ProgressAnalytics() {
  const { tasks, subjects } = useStudyData();
  const count = (s) => tasks.filter((t) => t.status === s).length;
  const today = tasks.filter((t) => t.date === todayISO());
  const todayDone = today.filter((t) => t.status === "completed").reduce((n, t) => n + hoursOf(t), 0);
  const todayPlanned = today.reduce((n, t) => n + hoursOf(t), 0);
  const weekDone = weeklyStudy.reduce((n, d) => n + d.hours, 0);
  const weekTarget = weeklyStudy.reduce((n, d) => n + d.target, 0);

  const donut = ["completed", "pending", "missed"].map((s) => ({ name: STATUS[s].label, value: count(s), color: STATUS[s].color }));
  const bySubject = subjects.map((s) => {
    const list = tasks.filter((t) => t.subjectId === s.id);
    return { ...s, done: list.filter((t) => t.status === "completed").length, total: list.length };
  });

  const feedback = [
    "Your study time was below target on Wednesday and Sunday. Try moving one session earlier in the day.",
    "Database Systems has the nearest exam after Data Structures. Spread its remaining sessions across the week.",
    "Missed sessions are concentrated in the evening. Consider scheduling harder topics before 6 PM.",
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Today" value={`${todayDone.toFixed(1)} / ${todayPlanned.toFixed(1)} h`} hint="Studied of planned" />
        <StatCard label="This week" value={`${weekDone} / ${weekTarget} h`} hint="Studied of target" />
        <StatCard label="Completed tasks" value={count("completed")} />
        <StatCard label="Missed tasks" value={count("missed")} />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Study time" description="Hours studied per day against target" />
          <CardBody>
            <WeeklyChart data={weeklyStudy} height={280} />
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

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Subject-wise progress" description="Completed sessions per subject" />
          <CardBody className="space-y-4">
            {bySubject.map((s) => (
              <div key={s.id}>
                <div className="mb-1.5 flex justify-between text-sm">
                  <span className="font-medium">{s.name}</span>
                  <span className="text-muted">
                    {s.done} of {s.total}
                  </span>
                </div>
                <ProgressBar value={s.done} max={s.total} label={`${s.name} progress`} />
              </div>
            ))}
          </CardBody>
        </Card>
        <Card>
          <CardHeader title="Weekly AI feedback" description="Sample feedback. Personalised feedback is generated in a later phase." />
          <CardBody>
            <ul className="space-y-3 text-sm">
              {feedback.map((f) => (
                <li key={f} className="border-l-2 border-brand-600 pl-3">
                  {f}
                </li>
              ))}
            </ul>
          </CardBody>
        </Card>
      </div>
    </div>
  );
}
