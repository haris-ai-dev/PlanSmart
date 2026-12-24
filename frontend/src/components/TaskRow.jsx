import { useState } from "react";
import { Badge } from "./ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { useToast } from "./Toast.jsx";
import { getErrorMessage } from "../services/errors.js";
import { formatDate } from "../utils/dates";

export default function TaskRow({ task, showDate = false, onSelect, selected }) {
  const { setTaskStatus } = useStudyData();
  const notify = useToast();
  const [busy, setBusy] = useState(false);
  const done = task.status === "completed";

  const toggle = async () => {
    setBusy(true);
    try {
      await setTaskStatus(task.id, done ? "pending" : "completed");
    } catch (err) {
      notify("error", getErrorMessage(err, "The task could not be updated."));
    } finally {
      setBusy(false);
    }
  };

  const when = [
    showDate && task.date ? formatDate(task.date, { day: "numeric", month: "short" }) : null,
    task.hasTime ? `${task.start}–${task.end}` : null,
  ].filter(Boolean).join(", ");

  return (
    <li className={`flex items-center gap-3 px-5 py-3 ${selected ? "bg-brand-50" : ""}`}>
      <input
        type="checkbox"
        checked={done}
        disabled={busy}
        onChange={toggle}
        className="h-4 w-4 accent-brand-600"
        aria-label={`Mark "${task.title}" as ${done ? "pending" : "completed"}`}
      />
      <button type="button" onClick={() => onSelect?.(task.id)} className="min-w-0 flex-1 text-left">
        <p className={`truncate text-sm font-medium ${done ? "text-muted line-through" : ""}`}>{task.title}</p>
        <p className="truncate text-xs text-muted">
          {task.subjectName}
          {when && ` · ${when}`}
        </p>
      </button>
      <Badge status={task.status} />
    </li>
  );
}
