// Display helpers only. All scheduling logic (planning, conflicts, rescheduling) lives in the backend.
export const toMin = (t) => {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
};
export const hoursOf = (t) => (t.start && t.end ? (toMin(t.end) - toMin(t.start)) / 60 : 0);
export const byDateTime = (a, b) => `${a.date ?? "9999"}${a.start ?? "00:00"}`.localeCompare(`${b.date ?? "9999"}${b.start ?? "00:00"}`);
export const formatMinutes = (m) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60 ? `${m % 60} min` : ""}`.trim() : `${m} min`);
