import { createContext, useContext, useMemo, useState } from "react";
import { seedSubjects, seedTasks } from "../data/seed";
import { todayISO } from "../utils/dates";

const StudyContext = createContext(null);

const nowHHMM = () => {
  const d = new Date();
  return `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}`;
};
const nextId = (list) => list.reduce((max, x) => Math.max(max, x.id), 0) + 1;

export function StudyDataProvider({ children }) {
  const [subjects, setSubjects] = useState(seedSubjects);
  const [rawTasks, setRawTasks] = useState(seedTasks);

  // A pending session whose end time has passed is shown as missed.
  const tasks = useMemo(() => {
    const today = todayISO();
    const now = nowHHMM();
    return rawTasks.map((t) =>
      t.status === "pending" && (t.date < today || (t.date === today && t.end <= now))
        ? { ...t, status: "missed" }
        : t
    );
  }, [rawTasks]);

  const value = useMemo(
    () => ({
      subjects,
      tasks,
      getSubject: (id) => subjects.find((s) => s.id === id),
      addSubject: (s) => setSubjects((l) => [...l, { ...s, id: nextId(l) }]),
      updateSubject: (id, s) => setSubjects((l) => l.map((x) => (x.id === id ? { ...x, ...s } : x))),
      deleteSubject: (id) => {
        setSubjects((l) => l.filter((x) => x.id !== id));
        setRawTasks((l) => l.filter((t) => t.subjectId !== id));
      },
      addTasks: (list) =>
        setRawTasks((l) => {
          let id = nextId(l);
          return [...l, ...list.map((t) => ({ ...t, id: id++ }))];
        }),
      setTaskStatus: (id, status) =>
        setRawTasks((l) => l.map((t) => (t.id === id ? { ...t, status } : t))),
      rescheduleTasks: (proposals) =>
        setRawTasks((l) =>
          l.map((t) => {
            const p = proposals.find((x) => x.task.id === t.id);
            return p ? { ...t, date: p.date, start: p.start, end: p.end, status: "pending" } : t;
          })
        ),
    }),
    [subjects, tasks]
  );

  return <StudyContext.Provider value={value}>{children}</StudyContext.Provider>;
}

export const useStudyData = () => useContext(StudyContext);
