import { addDays, toISO } from "./dates";

export const toMin = (t) => {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
};
export const fromMin = (m) =>
  `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
export const durationMin = (start, end) => toMin(end) - toMin(start);
export const hoursOf = (t) => durationMin(t.start, t.end) / 60;
export const byDateTime = (a, b) => (a.date + a.start).localeCompare(b.date + b.start);

const overlaps = (a, b) => toMin(a.start) < toMin(b.end) && toMin(b.start) < toMin(a.end);
const SLOT_STARTS = ["08:00", "13:00", "19:00"];

/** Free two-hour windows over the next few days (no overlap with pending sessions). */
export function findSlots(tasks, days = 5) {
  const now = new Date();
  const nowMin = now.getHours() * 60 + now.getMinutes();
  const slots = [];
  for (let i = 0; i < days; i++) {
    const date = toISO(addDays(now, i));
    for (const s of SLOT_STARTS) {
      const slot = { date, start: s, end: fromMin(toMin(s) + 120) };
      const busy = tasks.some((t) => t.date === date && t.status === "pending" && overlaps(t, slot));
      const past = i === 0 && toMin(s) <= nowMin;
      if (!busy && !past) slots.push(slot);
    }
  }
  return slots;
}

export function proposeReschedule(missed, slots) {
  return missed
    .map((task, i) => {
      const slot = slots[i];
      if (!slot) return null;
      return {
        task,
        date: slot.date,
        start: slot.start,
        end: fromMin(toMin(slot.start) + durationMin(task.start, task.end)),
      };
    })
    .filter(Boolean);
}

/** Builds a 7-day preview timetable from the selected subjects and preferences. */
export function buildStudyPlan({ subjects, hoursPerDay, priority }) {
  const ordered = [...subjects];
  if (priority === "exam") ordered.sort((a, b) => a.examDate.localeCompare(b.examDate));
  if (priority === "weak") {
    const count = (s) => s.weakTopics.split(",").filter((x) => x.trim()).length;
    ordered.sort((a, b) => count(b) - count(a));
  }
  const sessions = [];
  let k = 0;
  for (let d = 1; d <= 7; d++) {
    const date = toISO(addDays(new Date(), d));
    for (let s = 0; s < hoursPerDay; s++) {
      const subject = ordered[k % ordered.length];
      const topics = subject.weakTopics.split(",").map((x) => x.trim()).filter(Boolean);
      const topic = topics.length ? topics[Math.floor(k / ordered.length) % topics.length] : "General revision";
      sessions.push({
        title: topic,
        subjectId: subject.id,
        date,
        start: fromMin(16 * 60 + s * 60),
        end: fromMin(16 * 60 + (s + 1) * 60),
        status: "pending",
      });
      k++;
    }
  }
  return sessions;
}
