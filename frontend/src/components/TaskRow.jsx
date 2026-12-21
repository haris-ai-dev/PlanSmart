import { Badge } from "./ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { formatDate } from "../utils/dates";

export default function TaskRow({ task, showDate = false, onSelect, selected }) {
  const { getSubject, setTaskStatus } = useStudyData();
  const subject = getSubject(task.subjectId);
  const done = task.status === "completed";
  return (
    <li
      className={`flex items-center gap-3 px-5 py-3 ${selected ? "bg-brand-50" : ""}`}
    >
      <input
        type="checkbox"
        checked={done}
        onChange={() => setTaskStatus(task.id, done ? "pending" : "completed")}
        className="h-4 w-4 accent-brand-600"
        aria-label={`Mark "${task.title}" as ${done ? "pending" : "completed"}`}
      />
      <button type="button" onClick={() => onSelect?.(task.id)} className="min-w-0 flex-1 text-left">
        <p className={`truncate text-sm font-medium ${done ? "text-muted line-through" : ""}`}>{task.title}</p>
        <p className="truncate text-xs text-muted">
          {subject?.name} · {showDate && `${formatDate(task.date, { day: "numeric", month: "short" })}, `}
          {task.start}–{task.end}
        </p>
      </button>
      <Badge status={task.status} />
    </li>
  );
}
