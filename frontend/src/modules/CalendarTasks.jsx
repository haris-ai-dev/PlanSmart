import { useMemo, useState } from "react";
import FullCalendar from "@fullcalendar/react";
import dayGridPlugin from "@fullcalendar/daygrid";
import timeGridPlugin from "@fullcalendar/timegrid";
import interactionPlugin from "@fullcalendar/interaction";
import { Badge, Button, Card, CardHeader, EmptyState, STATUS } from "../components/ui.jsx";
import { useToast } from "../components/Toast.jsx";
import { getErrorMessage } from "../services/errors.js";
import TaskRow from "../components/TaskRow.jsx";
import Rescheduler from "./Rescheduler.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { byDateTime } from "../utils/schedule";
import { formatDate } from "../utils/dates";

const FILTERS = ["all", "pending", "completed", "missed"];

export default function CalendarTasks() {
  const { tasks, setTaskStatus } = useStudyData();
  const notify = useToast();
  const [updating, setUpdating] = useState(false);
  const [tab, setTab] = useState("calendar");
  const [filter, setFilter] = useState("all");
  const [selectedId, setSelectedId] = useState(null);

  const missedCount = tasks.filter((t) => t.status === "missed").length;
  const selected = tasks.find((t) => t.id === selectedId);
  const visible = useMemo(
    () => tasks.filter((t) => filter === "all" || t.status === filter).sort(byDateTime),
    [tasks, filter]
  );
  const changeStatus = async (task, status) => {
    setUpdating(true);
    try {
      await setTaskStatus(task.id, status);
    } catch (err) {
      notify("error", getErrorMessage(err, "The task could not be updated."));
    } finally {
      setUpdating(false);
    }
  };

  const events = tasks
    .filter((t) => t.date)
    .map((t) => ({
      id: String(t.id),
      title: t.title,
      start: t.hasTime ? `${t.date}T${t.start}` : t.date,
      end: t.hasTime ? `${t.date}T${t.end}` : undefined,
      allDay: !t.hasTime,
      backgroundColor: STATUS[t.status].color,
      borderColor: STATUS[t.status].color,
    }));

  return (
    <div>
      <div className="mb-5 flex gap-1 border-b border-line">
        {[
          ["calendar", "Calendar and tasks"],
          ["reschedule", "Rescheduling"],
        ].map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`-mb-px border-b-2 px-4 py-2.5 text-sm font-medium ${
              tab === id ? "border-brand-600 text-brand-700" : "border-transparent text-muted hover:text-ink"
            }`}
          >
            {label}
            {id === "reschedule" && missedCount > 0 && (
              <span className="ml-2 rounded-full bg-red-50 px-2 py-0.5 text-xs text-danger">{missedCount}</span>
            )}
          </button>
        ))}
      </div>

      {tab === "reschedule" ? (
        <Rescheduler />
      ) : (
        <div className="grid gap-6 xl:grid-cols-3">
          <Card className="xl:col-span-2">
            <div className="p-4">
              <FullCalendar
                plugins={[dayGridPlugin, timeGridPlugin, interactionPlugin]}
                initialView="dayGridMonth"
                headerToolbar={{ left: "prev,next today", center: "title", right: "dayGridMonth,timeGridWeek,timeGridDay" }}
                buttonText={{ today: "Today", month: "Month", week: "Week", day: "Day" }}
                events={events}
                eventClick={(info) => setSelectedId(Number(info.event.id))}
                height="auto"
                nowIndicator
                slotMinTime="07:00:00"
                slotMaxTime="23:00:00"
              />
              <div className="mt-4 flex flex-wrap gap-4 text-xs text-muted">
                {Object.values(STATUS).map((s) => (
                  <span key={s.label} className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-sm" style={{ background: s.color }} />
                    {s.label}
                  </span>
                ))}
              </div>
            </div>
          </Card>

          <div className="space-y-6">
            {selected && (
              <Card>
                <CardHeader title="Session details" action={<Badge status={selected.status} />} />
                <div className="space-y-1 p-5 text-sm">
                  <p className="font-medium">{selected.title}</p>
                  <p className="text-muted">{selected.subjectName}</p>
                  <p className="text-muted">
                    {selected.date ? formatDate(selected.date) : "No date"}
                    {selected.hasTime && `, ${selected.start}–${selected.end}`}
                  </p>
                  <div className="pt-3">
                    {selected.status === "completed" ? (
                      <Button size="sm" variant="secondary" loading={updating} onClick={() => changeStatus(selected, "pending")}>
                        Mark as pending
                      </Button>
                    ) : (
                      <Button size="sm" loading={updating} onClick={() => changeStatus(selected, "completed")}>
                        Mark as completed
                      </Button>
                    )}
                  </div>
                </div>
              </Card>
            )}
            <Card>
              <CardHeader title="Tasks" />
              <div className="flex gap-1 border-b border-line px-5 py-2.5">
                {FILTERS.map((f) => (
                  <button
                    key={f}
                    onClick={() => setFilter(f)}
                    className={`rounded px-2.5 py-1 text-xs font-medium capitalize ${filter === f ? "bg-ink text-white" : "text-muted hover:bg-canvas"}`}
                  >
                    {f}
                  </button>
                ))}
              </div>
              {visible.length === 0 ? (
                <EmptyState title="No tasks here" message="Tasks matching this filter will appear here." />
              ) : (
                <ul className="max-h-[420px] divide-y divide-line overflow-y-auto">
                  {visible.map((t) => (
                    <TaskRow key={t.id} task={t} showDate onSelect={setSelectedId} selected={t.id === selectedId} />
                  ))}
                </ul>
              )}
            </Card>
          </div>
        </div>
      )}
    </div>
  );
}
