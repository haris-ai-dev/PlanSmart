// The only place where backend field names (snake_case) are converted to frontend names (camelCase).
export const hhmm = (t) => (t ? t.slice(0, 5) : null);

export const mapExam = (e) => ({ id: e.id, subjectId: e.subject_id, title: e.title, examDate: e.exam_date, notes: e.notes });

export const mapSubject = (s) => ({
  id: s.id,
  name: s.name,
  weakTopics: s.weak_topics,
  hoursPerWeek: s.hours_per_week,
  examDate: s.exam_date,
  exams: s.exams.map(mapExam),
});

export const subjectToApi = (f) => ({
  name: f.name,
  weak_topics: f.weakTopics ?? "",
  hours_per_week: Number(f.hoursPerWeek),
  exam_date: f.examDate || null,
});

/** One row per backend task; date and times come from the study session the task belongs to. */
export function mapTasks(tasks, sessions) {
  const byId = new Map(sessions.map((s) => [s.id, s]));
  return tasks.map((t) => {
    const s = t.session_id ? byId.get(t.session_id) : null;
    return {
      id: t.id,
      title: t.title,
      subjectId: t.subject_id,
      subjectName: t.subject_name,
      sessionId: t.session_id,
      date: s ? s.session_date : t.due_date,
      start: s ? hhmm(s.start_time) : null,
      end: s ? hhmm(s.end_time) : null,
      hasTime: Boolean(s),
      status: t.status,
    };
  });
}

export const plannedToApi = (p) => ({
  subject_id: p.subject_id,
  topic: p.topic,
  session_date: p.session_date,
  start_time: p.start_time,
  end_time: p.end_time,
  priority: p.priority ?? null,
  break_after_minutes: p.break_after_minutes ?? null,
});
