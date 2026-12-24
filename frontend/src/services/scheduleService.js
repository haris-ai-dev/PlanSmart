import api from "./api.js";

export const listSessions = () => api.get("/study-sessions").then((r) => r.data);
export const listTasks = () => api.get("/tasks").then((r) => r.data);
export const updateTaskStatus = (id, status) => api.patch(`/tasks/${id}`, { status }).then((r) => r.data);
export const reschedule = (daysAhead, dryRun) =>
  api.post("/reschedule", { days_ahead: daysAhead, dry_run: dryRun }).then((r) => r.data);
