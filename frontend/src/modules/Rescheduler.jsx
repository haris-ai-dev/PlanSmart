import { useState } from "react";
import { Alert, Button, Card, CardBody, CardHeader, EmptyState, ErrorState, Select, Spinner } from "../components/ui.jsx";
import useAsync from "../hooks/useAsync.js";
import { useStudyData } from "../hooks/useStudyData.jsx";
import * as scheduleService from "../services/scheduleService.js";
import { getErrorMessage } from "../services/errors.js";
import { byDateTime } from "../utils/schedule";
import { formatDate } from "../utils/dates";

const when = (date, start, end) =>
  `${formatDate(date, { weekday: "short", day: "numeric", month: "short" })}, ${start.slice(0, 5)}${end ? `–${end.slice(0, 5)}` : ""}`;

export default function Rescheduler() {
  const { tasks, refresh } = useStudyData();
  const [daysAhead, setDaysAhead] = useState("7");
  const [applying, setApplying] = useState(false);
  const [result, setResult] = useState(null);
  const [actionError, setActionError] = useState(null);

  const missed = tasks.filter((t) => t.status === "missed" && t.hasTime).sort(byDateTime);
  const pending = tasks.filter((t) => t.status === "pending").length;
  // The backend decides every proposed move (dry run); nothing is changed until the student confirms.
  const preview = useAsync(() => scheduleService.reschedule(Number(daysAhead), true), [daysAhead, missed.length]);

  const apply = async () => {
    if (applying) return;
    setApplying(true);
    setActionError(null);
    try {
      const res = await scheduleService.reschedule(Number(daysAhead), false);
      setResult(res);
      await refresh();
    } catch (err) {
      setActionError(getErrorMessage(err, "The sessions could not be rescheduled."));
    } finally {
      setApplying(false);
    }
  };

  const proposals = preview.data?.rescheduled ?? [];
  const unplaced = preview.data?.unscheduled ?? [];

  return (
    <div className="space-y-6">
      {result && <Alert type={result.rescheduled.length ? "success" : "info"}>{result.message}</Alert>}
      {actionError && <Alert type="error">{actionError}</Alert>}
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
                    {t.subjectName} · was {when(t.date, t.start, t.end)}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <CardHeader title="Rescheduling window" description="Sessions are placed in free time inside your study hours." />
          <CardBody className="space-y-4">
            <Select id="daysAhead" label="Look for free slots in the next" value={daysAhead} onChange={(e) => { setDaysAhead(e.target.value); setResult(null); }}>
              {[3, 7, 14].map((d) => (
                <option key={d} value={d}>
                  {d} days
                </option>
              ))}
            </Select>
            {unplaced.length > 0 && (
              <div className="space-y-2">
                {unplaced.map((u) => (
                  <Alert key={u.session_id} type="error">
                    <strong>{u.topic}:</strong> {u.reason}
                  </Alert>
                ))}
              </div>
            )}
          </CardBody>
        </Card>
      </div>

      <Card>
        <CardHeader
          title="Proposed timetable changes"
          action={
            <Button size="sm" loading={applying} disabled={proposals.length === 0 || preview.loading} onClick={apply}>
              Reschedule {proposals.length || ""} session{proposals.length === 1 ? "" : "s"}
            </Button>
          }
        />
        {preview.loading && !preview.data ? (
          <Spinner label="Checking free slots..." />
        ) : preview.error ? (
          <ErrorState message={preview.error} onRetry={preview.reload} />
        ) : proposals.length === 0 ? (
          <EmptyState title="No changes proposed" message={preview.data?.message ?? "Proposed moves for missed sessions will appear here."} />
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
                  <tr key={p.session_id}>
                    <td className="px-5 py-3">
                      <span className="font-medium">{p.topic}</span>
                      <span className="block text-xs text-muted">{p.subject_name}</span>
                    </td>
                    <td className="px-3 py-3 text-muted">{when(p.from_date, p.from_start)}</td>
                    <td className="px-5 py-3">{when(p.to_date, p.to_start, p.to_end)}</td>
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
