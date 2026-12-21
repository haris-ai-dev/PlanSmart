import { useMemo, useState } from "react";
import { Alert, Button, Card, CardHeader, EmptyState } from "../components/ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { findSlots, proposeReschedule, byDateTime } from "../utils/schedule";
import { formatDate } from "../utils/dates";

const when = (date, start, end) => `${formatDate(date, { weekday: "short", day: "numeric", month: "short" })}, ${start}–${end}`;

export default function Rescheduler() {
  const { tasks, getSubject, rescheduleTasks } = useStudyData();
  const [done, setDone] = useState(null);

  const missed = useMemo(() => tasks.filter((t) => t.status === "missed").sort(byDateTime), [tasks]);
  const pending = tasks.filter((t) => t.status === "pending").length;
  const slots = useMemo(() => findSlots(tasks), [tasks]);
  const proposals = useMemo(() => proposeReschedule(missed, slots), [missed, slots]);

  const apply = () => {
    rescheduleTasks(proposals);
    setDone(`${proposals.length} session${proposals.length === 1 ? "" : "s"} moved to new slots.`);
  };

  return (
    <div className="space-y-6">
      {done && <Alert type="success">{done}</Alert>}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader title="Missed sessions" description={`${pending} other sessions are still pending`} />
          {missed.length === 0 ? (
            <EmptyState title="Nothing to reschedule" message="You have no missed sessions. Keep going." />
          ) : (
            <ul className="divide-y divide-line">
              {missed.map((t) => (
                <li key={t.id} className="px-5 py-3 text-sm">
                  <p className="font-medium">{t.title}</p>
                  <p className="text-xs text-muted">
                    {getSubject(t.subjectId)?.name} · was {when(t.date, t.start, t.end)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <CardHeader title="Available study slots" description="Free two-hour windows in the next 5 days" />
          {slots.length === 0 ? (
            <EmptyState title="No free slots" message="Your next 5 days are fully booked. Clear a session in the calendar to free a slot." />
          ) : (
            <ul className="max-h-72 divide-y divide-line overflow-y-auto">
              {slots.map((s, i) => (
                <li key={i} className="px-5 py-2.5 text-sm">
                  {when(s.date, s.start, s.end)}
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
      <Card>
        <CardHeader
          title="Proposed timetable changes"
          action={
            <Button size="sm" disabled={proposals.length === 0} onClick={apply}>
              Reschedule {proposals.length || ""} session{proposals.length === 1 ? "" : "s"}
            </Button>
          }
        />
        {proposals.length === 0 ? (
          <EmptyState title="No changes proposed" message="Proposed moves for missed sessions will appear here." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[560px] text-left text-sm">
              <thead className="border-b border-line text-muted">
                <tr>
                  <th className="px-5 py-3 font-medium">Session</th>
                  <th className="px-3 py-3 font-medium">Missed slot</th>
                  <th className="px-5 py-3 font-medium">New slot</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {proposals.map((p) => (
                  <tr key={p.task.id}>
                    <td className="px-5 py-3 font-medium">{p.task.title}</td>
                    <td className="px-3 py-3 text-muted">{when(p.task.date, p.task.start, p.task.end)}</td>
                    <td className="px-5 py-3">{when(p.date, p.start, p.end)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
