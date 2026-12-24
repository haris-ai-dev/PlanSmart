import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { useAuth } from "./useAuth.jsx";
import * as subjectService from "../services/subjectService.js";
import * as scheduleService from "../services/scheduleService.js";
import { getErrorMessage } from "../services/errors.js";
import { mapExam, mapSubject, mapTasks, subjectToApi } from "../utils/mappers.js";

const StudyContext = createContext(null);
const INITIAL = { subjects: [], exams: [], tasks: [], loading: true, error: null };

/** Holds the signed-in student's data. Every change goes through the API and is then reloaded from the database. */
export function StudyDataProvider({ children }) {
  const { user } = useAuth();
  const userId = user?.id ?? null;
  const [state, setState] = useState(INITIAL);

  const load = useCallback(async (silent = false) => {
    if (!silent) setState((s) => ({ ...s, loading: true, error: null }));
    try {
      const [subjects, exams, sessions, tasks] = await Promise.all([
        subjectService.listSubjects(),
        subjectService.listExams(),
        scheduleService.listSessions(),
        scheduleService.listTasks(),
      ]);
      setState({
        subjects: subjects.map(mapSubject),
        exams: exams.map(mapExam),
        tasks: mapTasks(tasks, sessions),
        loading: false,
        error: null,
      });
    } catch (err) {
      setState((s) => ({ ...s, loading: false, error: getErrorMessage(err) }));
    }
  }, []);

  useEffect(() => {
    if (userId) load();
    else setState(INITIAL);
  }, [userId, load]);

  const value = useMemo(() => {
    const after = (promise) => promise.then(() => load(true));
    return {
      ...state,
      reload: () => load(),
      refresh: () => load(true),
      getSubject: (id) => state.subjects.find((s) => s.id === id),
      addSubject: (data) => after(subjectService.createSubject(subjectToApi(data))),
      updateSubject: (id, data) => after(subjectService.updateSubject(id, subjectToApi(data))),
      deleteSubject: (id) => after(subjectService.deleteSubject(id)),
      addExam: (data) =>
        after(subjectService.createExam({ subject_id: Number(data.subjectId), title: data.title, exam_date: data.examDate, notes: data.notes || null })),
      deleteExam: (id) => after(subjectService.deleteExam(id)),
      setTaskStatus: (id, status) => after(scheduleService.updateTaskStatus(id, status)),
    };
  }, [state, load]);

  return <StudyContext.Provider value={value}>{children}</StudyContext.Provider>;
}

export const useStudyData = () => useContext(StudyContext);
