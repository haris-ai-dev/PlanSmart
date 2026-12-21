import { Link } from "react-router-dom";
import { BookOpen, CalendarDays, Sparkles, Timer } from "lucide-react";
import { Card, CardBody, CardHeader, EmptyState, PageHeader, ProgressBar, StatCard } from "../components/ui.jsx";
import TaskRow from "../components/TaskRow.jsx";
import WeeklyChart from "../components/WeeklyChart.jsx";
import { useAuth } from "../hooks/useAuth.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { weeklyStudy } from "../data/seed";
import { daysUntil, formatDate, todayISO } from "../utils/dates";
import { byDateTime, hoursOf } from "../utils/schedule";

const ACTIONS = [
  { to: "/subjects", label: "Add a subject", icon: BookOpen },
  { to: "/planner", label: "Generate a plan", icon: Sparkles },
  { to: "/pomodoro", label: "Start a focus session", icon: Timer },
  { to: "/calendar", label: "Open calendar", icon: CalendarDays },
];

export default function DashboardPage() {
  const { user } = useAuth();
  const { tasks, subjects } = useStudyData();

  const hour = new Date().getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening";
  const today = tasks.filter((t) => t.date === todayISO()).sort(byDateTime);
  const doneToday = today.filter((t) => t.status === "completed");
  const hoursDone = doneToday.reduce((n, t) => n + hoursOf(t), 0);
  const hoursPlanned = today.reduce((n, t) => n + hoursOf(t), 0);
  const exams = [...subjects].filter((s) => daysUntil(s.examDate) >= 0).sort((a, b) => a.examDate.localeCompare(b.examDate));
  const missed = tasks.filter((t) => t.status === "missed").length;

  const suggestions = [];
  if (missed > 0) suggestions.push(`You have ${missed} missed session${missed > 1 ? "s" : ""}. Reschedule them from Calendar & Tasks.`);
  if (exams[0]) suggestions.push(`${exams[0].name} is your nearest exam, in ${daysUntil(exams[0].examDate)} days. Focus on ${exams[0].weakTopics.split(",")[0]?.trim() || "revision"} first.`);
  if (today.length === 0) suggestions.push("Nothing is planned for today. Generate a plan to fill your week.");

  return (
    <>
      <PageHeader
        title={`${greeting}, ${user.name.split(" ")[0]}`}
        description={`${today.length - doneToday.length} of ${today.length} sessions left today. ${exams.length} exam${exams.length === 1 ? "" : "s"} coming up.`}
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Sessions today" value={today.length} hint={`${doneToday.length} completed`} />
        <StatCard label="Study hours today" value={`${hoursDone.toFixed(1)} h`} hint={`of ${hoursPlanned.toFixed(1)} h planned`} />
        <StatCard label="Next exam" value={exams[0] ? `${daysUntil(exams[0].examDate)} days` : "None"} hint={exams[0]?.name} />
        <StatCard label="Missed sessions" value={missed} hint={missed ? "Needs rescheduling" : "All on track"} />
      </div>

      <div className="mt-6 grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader title="Today's tasks" description="Tick a task when you finish it." />
          {today.length === 0 ? (
            <EmptyState title="No tasks today" message="Generate a study plan to schedule your next sessions." action={<Link to="/planner" className="text-sm font-medium text-brand-700 underline">Open the planner</Link>} />
          ) : (
            <ul className="divide-y divide-line">
              {today.map((t) => (
                <TaskRow key={t.id} task={t} />
              ))}
            </ul>
          )}
          <div className="border-t border-line px-5 py-4">
            <div className="mb-2 flex justify-between text-sm">
              <span className="font-medium">Daily study progress</span>
              <span className="text-muted">{hoursPlanned ? Math.round((hoursDone / hoursPlanned) * 100) : 0}%</span>
            </div>
            <ProgressBar value={hoursDone} max={hoursPlanned} label="Daily study progress" />
          </div>
        </Card>

        <Card>
          <CardHeader title="Upcoming exams" />
          {exams.length === 0 ? (
            <EmptyState title="No upcoming exams" message="Add a subject with an exam date to see it here." />
          ) : (
            <ul className="divide-y divide-line">
              {exams.slice(0, 5).map((s) => (
                <li key={s.id} className="flex items-center justify-between px-5 py-3 text-sm">
                  <span>
                    <span className="block font-medium">{s.name}</span>
                    <span className="text-xs text-muted">{formatDate(s.examDate)}</span>
                  </span>
                  <span className="font-medium">{daysUntil(s.examDate)} days</span>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader title="Weekly analytics" description="Hours studied per day against target" />
          <CardBody>
            <WeeklyChart data={weeklyStudy} />
          </CardBody>
        </Card>

        <div className="space-y-6">
          <Card>
            <CardHeader title="AI suggestions" />
            <CardBody>
              {suggestions.length === 0 ? (
                <p className="text-sm text-muted">You are on track. No suggestions right now.</p>
              ) : (
                <ul className="space-y-3 text-sm">
                  {suggestions.map((s) => (
                    <li key={s} className="border-l-2 border-brand-600 pl-3">
                      {s}
                    </li>
                  ))}
                </ul>
              )}
            </CardBody>
          </Card>
          <Card>
            <CardHeader title="Quick actions" />
            <div className="grid grid-cols-2 gap-2 p-4">
              {ACTIONS.map(({ to, label, icon: Icon }) => (
                <Link key={to} to={to} className="flex flex-col items-start gap-2 rounded-md border border-line p-3 text-sm font-medium hover:bg-canvas">
                  <Icon size={18} className="text-brand-600" />
                  {label}
                </Link>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </>
  );
}
