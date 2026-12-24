import api from "./api.js";

export const recordFocusSession = ({ minutes, taskId }) =>
  api.post("/pomodoro", { session_type: "focus", duration_minutes: minutes, completed: true, task_id: taskId ?? null }).then((r) => r.data);
export const history = (dateFrom) => api.get("/pomodoro", { params: { date_from: dateFrom } }).then((r) => r.data);
