import api from "./api.js";

export const listSubjects = () => api.get("/subjects").then((r) => r.data);
export const createSubject = (data) => api.post("/subjects", data).then((r) => r.data);
export const updateSubject = (id, data) => api.put(`/subjects/${id}`, data).then((r) => r.data);
export const deleteSubject = (id) => api.delete(`/subjects/${id}`);

export const listExams = () => api.get("/exams").then((r) => r.data);
export const createExam = (data) => api.post("/exams", data).then((r) => r.data);
export const deleteExam = (id) => api.delete(`/exams/${id}`);
