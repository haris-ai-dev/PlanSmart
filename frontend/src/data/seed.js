import { addDays, toISO } from "../utils/dates";

const day = (n) => toISO(addDays(new Date(), n));

// Sample data used until the backend is connected (Phase 8).
export const seedSubjects = [
  { id: 1, name: "Data Structures", examDate: day(12), weakTopics: "Graphs, Dynamic programming", hoursPerWeek: 8 },
  { id: 2, name: "Database Systems", examDate: day(16), weakTopics: "Normalization, Transactions", hoursPerWeek: 6 },
  { id: 3, name: "Software Engineering", examDate: day(20), weakTopics: "UML diagrams, Testing", hoursPerWeek: 5 },
  { id: 4, name: "Calculus II", examDate: day(25), weakTopics: "Series, Multiple integrals", hoursPerWeek: 6 },
];

export const seedTasks = [
  { id: 1, title: "Graph traversal practice", subjectId: 1, date: day(-2), start: "16:00", end: "17:30", status: "missed" },
  { id: 2, title: "Normalization exercises", subjectId: 2, date: day(-1), start: "18:00", end: "19:00", status: "completed" },
  { id: 3, title: "Revise UML notes", subjectId: 3, date: day(-1), start: "20:00", end: "21:00", status: "missed" },
  { id: 4, title: "Dynamic programming problems", subjectId: 1, date: day(0), start: "09:00", end: "10:30", status: "completed" },
  { id: 5, title: "Transactions and ACID", subjectId: 2, date: day(0), start: "14:00", end: "15:30", status: "pending" },
  { id: 6, title: "Series convergence tests", subjectId: 4, date: day(0), start: "18:00", end: "19:30", status: "pending" },
  { id: 7, title: "Testing techniques", subjectId: 3, date: day(1), start: "10:00", end: "11:00", status: "pending" },
  { id: 8, title: "Past paper: Data Structures", subjectId: 1, date: day(2), start: "15:00", end: "17:00", status: "pending" },
  { id: 9, title: "Multiple integrals", subjectId: 4, date: day(3), start: "17:00", end: "18:30", status: "pending" },
];

export const weeklyStudy = [
  { day: "Mon", hours: 2.5, target: 3 },
  { day: "Tue", hours: 3, target: 3 },
  { day: "Wed", hours: 1.5, target: 3 },
  { day: "Thu", hours: 3.5, target: 3 },
  { day: "Fri", hours: 2, target: 3 },
  { day: "Sat", hours: 4, target: 4 },
  { day: "Sun", hours: 1, target: 2 },
];
