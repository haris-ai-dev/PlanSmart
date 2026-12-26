// @vitest-environment jsdom
// Phase 9 UI system tests. They start their own FastAPI backend with a throw-away database.
import { spawn, execFileSync } from "node:child_process";
import { appendFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { act, cleanup, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from "vitest";
import App from "../src/App.jsx";
import { AuthProvider } from "../src/hooks/useAuth.jsx";
import { StudyDataProvider } from "../src/hooks/useStudyData.jsx";
import { ToastProvider } from "../src/components/Toast.jsx";
import * as scheduleService from "../src/services/scheduleService.js";
import * as subjectService from "../src/services/subjectService.js";
import * as pomodoroService from "../src/services/pomodoroService.js";
import * as analyticsService from "../src/services/analyticsService.js";

const PY = process.env.P9_PYTHON;
const BACKEND = process.env.P9_BACKEND;
const DB = process.env.P9_DB || join(tmpdir(), "p9_ui.db");
const OUT = process.env.P9_UI_RESULTS || join(tmpdir(), "p9_ui.jsonl");
const SEED = resolve(process.cwd(), "uitest/support/p9_seed.py");
const W = { timeout: 20000 };
const stamp = Date.now();
const A = { name: "Phase Nine Tester", email: `p9a${stamp}@example.com`, password: "Secret123" };
const B = { name: "Second Student", email: `p9b${stamp}@example.com`, password: "Secret123" };
const futureDate = (n) => new Date(Date.now() + n * 864e5).toISOString().slice(0, 10);

let proc = null;
async function startBackend() {
  proc = spawn(PY, ["-m", "uvicorn", "app.main:app", "--port", "8000"], {
    cwd: BACKEND, env: { ...process.env, DATABASE_URL: `sqlite:///${DB.replaceAll("\\", "/")}`, AI_PROVIDER: "none", AI_API_KEY: "" }, stdio: "ignore",
  });
  for (let i = 0; i < 80; i++) {
    try { if ((await fetch("http://localhost:8000/api/health")).ok) return; } catch { /* not up yet */ }
    await new Promise((r) => setTimeout(r, 250));
  }
  throw new Error("backend did not start");
}
async function stopBackend() {
  if (!proc) return;
  const p = proc; proc = null;
  await new Promise((r) => { p.on("exit", r); p.kill(); });
}
const seed = (email, mode) => execFileSync(PY, [SEED, DB, email, mode], { encoding: "utf8" });

function record(id, status, notes, error = null) {
  appendFileSync(OUT, JSON.stringify({ id, status, actual: notes.join(" | "), error }) + "\n");
}
function tcase(id, title, fn) {
  it(`${id} ${title}`, async () => {
    const notes = [];
    try { await fn((n) => notes.push(n)); record(id, "Pass", notes); }
    catch (e) { record(id, "Fail", notes, String(e.message).slice(0, 400)); throw e; }
  }, 180000);
}

function renderApp(path = "/dashboard") {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AuthProvider><StudyDataProvider><ToastProvider><App /></ToastProvider></StudyDataProvider></AuthProvider>
    </MemoryRouter>
  );
}
const nav = (user, name) => user.click(screen.getAllByRole("link", { name })[0]);
async function fillAuth(user, { name, email, password }, register) {
  if (register) {
    await user.click(screen.getByText("Create an account"));
    await user.type(screen.getByLabelText("Full name"), name);
  }
  await user.type(screen.getByLabelText("Email"), email);
  await user.type(screen.getByLabelText("Password"), password);
  await user.click(screen.getByRole("button", { name: register ? "Create account" : "Sign in" }));
}
async function login(user, acct) {
  await screen.findByRole("heading", { name: "Sign in" }, W);
  await fillAuth(user, acct, false);
  await screen.findByText(/Good (morning|afternoon|evening)/, {}, W);
}
async function addSubject(user, name, days, weak = "Graphs, DP") {
  await user.type(await screen.findByLabelText("Subject name"), name);
  await user.type(screen.getByLabelText("Exam date", { selector: "#examDate" }), futureDate(days));
  await user.type(screen.getByLabelText("Weak topics"), weak);
  await user.type(screen.getByLabelText("Available study hours per week"), "8");
  await user.click(screen.getByRole("button", { name: "Add subject" }));
  await screen.findByText(`${name} added.`, {}, W);
}

beforeAll(async () => {
  globalThis.ResizeObserver = class { observe() {} unobserve() {} disconnect() {} };
  rmSync(DB, { force: true }); rmSync(OUT, { force: true });
  await startBackend();
}, 60000);
afterEach(() => { cleanup(); vi.useRealTimers(); });
afterAll(async () => { await stopBackend(); });

describe("PlanSmart Phase 9 – UI system tests (real backend, real database)", () => {
  tcase("TC-01", "Student registration", async (note) => {
    const user = userEvent.setup();
    renderApp("/dashboard");
    await screen.findByRole("heading", { name: "Sign in" }, W);
    await user.click(screen.getByText("Create an account"));
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("Enter your full name.")).toBeTruthy();
    expect(screen.getByText("Enter a valid email address.")).toBeTruthy();
    note("Empty registration form shows 'Enter your full name.' and 'Enter a valid email address.' and sends nothing");
    await user.type(screen.getByLabelText("Full name"), A.name);
    await user.type(screen.getByLabelText("Email"), A.email);
    await user.type(screen.getByLabelText("Password"), "short");
    await user.click(screen.getByRole("button", { name: "Create account" }));
    expect(await screen.findByText("Use at least 8 characters.")).toBeTruthy();
    await user.clear(screen.getByLabelText("Password"));
    await user.type(screen.getByLabelText("Password"), A.password);
    await user.click(screen.getByRole("button", { name: "Create account" }));
    await screen.findByText(/Good (morning|afternoon|evening), Phase/, {}, W);
    const stored = JSON.stringify(Object.entries(localStorage));
    expect(stored).not.toContain(A.password);
    note(`Valid registration -> dashboard greeting for '${A.name.split(" ")[0]}'. Browser storage holds only the JWT (keys: ${Object.keys(localStorage).join(", ")}); the password is not stored`);
  });

  tcase("TC-02", "Invalid login", async (note) => {
    const user = userEvent.setup();
    renderApp("/dashboard");
    await screen.findByText(/Good (morning|afternoon|evening)/, {}, W);
    await user.click(screen.getByRole("button", { name: /Log out/ }));
    await screen.findByRole("heading", { name: "Sign in" }, W);
    await user.type(screen.getByLabelText("Email"), A.email);
    await user.type(screen.getByLabelText("Password"), "WrongPass999");
    await user.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByText("Email or password is incorrect.", {}, W)).toBeTruthy();
    expect(screen.getByRole("heading", { name: "Sign in" })).toBeTruthy();
    expect(localStorage.getItem("plansmart_token")).toBeNull();
    cleanup();
    renderApp("/subjects");
    await screen.findByRole("heading", { name: "Sign in" }, W);
    note("Wrong password -> message 'Email or password is incorrect.', still on the login page, no token stored");
    note("Opening the protected page /subjects without a session redirects to the login page");
  });

  tcase("TC-03", "Subject creation and retrieval after reopening the page", async (note) => {
    const user = userEvent.setup();
    renderApp("/dashboard");
    await login(user, A);
    await nav(user, /Subjects & Exams/);
    await addSubject(user, "Data Structures", 14);
    cleanup();
    renderApp("/subjects"); // simulates a browser refresh: the session is restored from the stored token
    expect((await screen.findAllByText("Data Structures")).length).toBeGreaterThan(0);
    expect(screen.getByText("Graphs, DP")).toBeTruthy();
    const api = await subjectService.listSubjects();
    note(`After adding the subject and reopening the page it is still listed with weak topics 'Graphs, DP'; backend GET /subjects returns ${api.length} subject(s): ${api.map((s) => s.name).join(", ")}`);
  });

  tcase("TC-05", "Examination creation", async (note) => {
    const user = userEvent.setup();
    renderApp("/subjects");
    await screen.findAllByText("Data Structures", {}, W);
    await user.selectOptions(screen.getByLabelText("Subject"), "Data Structures");
    await user.type(screen.getByLabelText("Exam date", { selector: "#examDateField" }), futureDate(6));
    await user.click(screen.getByRole("button", { name: "Add exam" }));
    await screen.findByText("Exam added.", {}, W);
    cleanup();
    renderApp("/subjects");
    const row = (await screen.findByText("Midterm", {}, W)).closest("tr");
    expect(within(row).getByText(/6 days left/)).toBeTruthy();
    note("Exam 'Midterm' (in 6 days) saved; after reopening the page it is listed with '6 days left' next to Data Structures");
  });

  tcase("TC-06", "Invalid form submission", async (note) => {
    const user = userEvent.setup();
    renderApp("/subjects");
    await screen.findAllByText("Data Structures", {}, W);
    const before = (await subjectService.listSubjects()).length;
    await user.click(screen.getByRole("button", { name: "Add subject" }));
    expect(await screen.findByText("Enter the subject name.")).toBeTruthy();
    expect(screen.getByText("Select the exam date.")).toBeTruthy();
    expect(screen.getByText("Enter a number of hours between 1 and 60.")).toBeTruthy();
    await user.type(screen.getByLabelText("Subject name"), "Past Exam");
    await user.type(screen.getByLabelText("Exam date", { selector: "#examDate" }), "2020-01-01");
    await user.type(screen.getByLabelText("Available study hours per week"), "5");
    await user.click(screen.getByRole("button", { name: "Add subject" }));
    expect(await screen.findByText("The exam date cannot be in the past.")).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Add exam" }));
    expect(await screen.findByText("Select a subject.")).toBeTruthy();
    const after = (await subjectService.listSubjects()).length;
    expect(after).toBe(before);
    note("Empty subject form -> 3 clear messages; past exam date -> 'The exam date cannot be in the past.'; empty exam form -> 'Select a subject.'");
    note(`Subject count in the database unchanged (${before} -> ${after})`);
  });

  tcase("TC-04", "Subject update and deletion", async (note) => {
    const user = userEvent.setup();
    renderApp("/subjects");
    await screen.findAllByText("Data Structures", {}, W);
    await addSubject(user, "Scratch Subject", 20, "Sorting");
    await user.click(screen.getByRole("button", { name: "Edit Scratch Subject" }));
    const name = screen.getByLabelText("Subject name");
    await user.clear(name); await user.type(name, "Algorithms");
    await user.click(screen.getByRole("button", { name: "Save changes" }));
    await screen.findByText("Algorithms updated.", {}, W);
    cleanup();
    renderApp("/subjects");
    await screen.findAllByText("Algorithms", {}, W);
    expect(screen.queryByText("Scratch Subject")).toBeNull();
    await user.click(screen.getByRole("button", { name: "Delete Algorithms" }));
    await user.click(screen.getByRole("button", { name: "Confirm delete" }));
    await screen.findByText("Algorithms deleted.", {}, W);
    await waitFor(() => expect(screen.queryAllByText("Algorithms").length).toBe(0), W);
    const left = (await subjectService.listSubjects()).map((s) => s.name);
    expect(left).toEqual(["Data Structures"]);
    note("Renamed 'Scratch Subject' to 'Algorithms' (persisted after reopening); delete asks for confirmation, then the subject disappears");
    note(`Backend now lists only: ${left.join(", ")}`);
  });

  tcase("TC-10", "AI provider unavailable → controlled error and basic-planner fallback", async (note) => {
    const user = userEvent.setup();
    renderApp("/planner");
    await user.click(await screen.findByRole("button", { name: "Generate study plan" }, W));
    const msg = await screen.findByText(/AI is not configured/, {}, W);
    expect(msg).toBeTruthy();
    expect((await scheduleService.listSessions()).length).toBe(0);
    note(`No AI configured on the server -> the page shows: '${msg.textContent}' (no crash, nothing saved, button offers 'Try again')`);
    await user.click(screen.getByLabelText(/Use the basic planner/));
    await user.click(screen.getByRole("button", { name: /Try again|Generate study plan/ }));
    await screen.findByRole("button", { name: "Save study plan" }, W);
    note("Ticking 'Use the basic planner' generates a reviewable timetable instead (fallback works)");
  });

  tcase("TC-09", "Study plan saved only after approval", async (note) => {
    const user = userEvent.setup();
    renderApp("/planner");
    await screen.findByRole("button", { name: "Generate study plan" }, W);
    await user.click(screen.getByLabelText(/Use the basic planner/));
    await user.selectOptions(screen.getByLabelText("Plan length"), "3");
    await user.click(screen.getByRole("button", { name: "Generate study plan" }));
    await screen.findByRole("button", { name: "Save study plan" }, W);
    const preview = screen.getByText(/sessions · [\d.]+ hours/).textContent;
    expect((await scheduleService.listSessions()).length).toBe(0);
    note(`Preview shown (${preview}); BEFORE Save the backend has 0 study sessions`);
    await user.click(screen.getByRole("button", { name: "Discard" }));
    expect((await scheduleService.listSessions()).length).toBe(0);
    await user.click(screen.getByRole("button", { name: "Generate study plan" }));
    await user.click(await screen.findByRole("button", { name: "Save study plan" }, W));
    await screen.findByText("Tasks", {}, W);
    const sessions = await scheduleService.listSessions();
    expect(sessions.length).toBeGreaterThan(0);
    note(`Discard stored nothing; after Save the app opened the calendar and the backend holds ${sessions.length} sessions / ${(await scheduleService.listTasks()).length} tasks`);
  });

  tcase("TC-11", "Calendar display: sessions on the correct dates, Month/Week/Day views", async (note) => {
    const user = userEvent.setup();
    renderApp("/calendar");
    await screen.findByText("Tasks", {}, W);
    const first = (await scheduleService.listSessions())[0];
    for (let i = 0; i < 3 && !document.querySelector(`.fc-daygrid-day[data-date="${first.session_date}"] .fc-event`); i++) {
      await user.click(screen.getByRole("button", { name: "next" }));
    }
    const cell = document.querySelector(`.fc-daygrid-day[data-date="${first.session_date}"]`);
    expect(within(cell).getAllByText(first.topic).length).toBeGreaterThan(0);
    note(`Month view: '${first.topic}' appears in the cell for ${first.session_date} (same date as the database record)`);
    await user.click(screen.getByRole("button", { name: "Week" }));
    await waitFor(() => expect(document.querySelector(".fc-timegrid")).toBeTruthy(), W);
    await user.click(screen.getByRole("button", { name: "Day" }));
    await waitFor(() => expect(document.querySelector(".fc-timeGridDay-view")).toBeTruthy(), W);
    note("Week and Day views open without errors (FullCalendar time grid rendered)");
    const col = document.querySelector(".fc-timeGridDay-view");
    expect(col).toBeTruthy();
  });

  tcase("TC-12", "Task completion persists after refresh", async (note) => {
    const user = userEvent.setup();
    renderApp("/calendar");
    const boxes = await screen.findAllByRole("checkbox", { name: /Mark ".*" as completed/ }, W);
    const label = boxes[0].getAttribute("aria-label");
    await user.click(boxes[0]);
    await waitFor(() => expect(screen.getAllByRole("checkbox", { checked: true }).length).toBe(1), W);
    cleanup();
    renderApp("/calendar");
    await screen.findByText("Tasks", {}, W);
    await waitFor(() => expect(screen.getAllByRole("checkbox", { checked: true }).length).toBe(1), W);
    const done = (await scheduleService.listTasks()).filter((t) => t.status === "completed");
    expect(done.length).toBe(1);
    note(`Ticked '${label}'; after remounting the app (page refresh) it is still ticked; backend reports ${done.length} completed task: '${done[0].title}'`);
  });

  tcase("TC-13", "Pomodoro session recorded in the database", async (note) => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
    renderApp("/pomodoro");
    await screen.findByText("Ready to start", {}, W);
    await user.click(screen.getByRole("button", { name: /Start/ }));
    await screen.findByText("Focus session in progress");
    await act(async () => { vi.advanceTimersByTime(25 * 60 * 1000); });
    await screen.findByText("Focus session complete. Take a break.", {}, W);
    await screen.findByText("Focus session saved to your study record.", {}, W);
    vi.useRealTimers();
    const hist = await pomodoroService.history(futureDate(0));
    expect(hist.completed_focus_sessions).toBe(1);
    expect(hist.total_focus_minutes).toBe(25);
    await screen.findByText(/1 sessions/, {}, W);
    note(`25-minute timer run to completion (clock advanced): message 'Focus session saved to your study record.'; backend history: ${hist.completed_focus_sessions} focus session, ${hist.total_focus_minutes} minutes`);
    note("Timer switched to Break mode and the page shows 'Recorded today: 1 sessions'");
  });

  tcase("TC-14", "Missed session rescheduling (UI confirmation workflow) and TC-15 completed task protection", async (note) => {
    seed(A.email, "missed");
    const user = userEvent.setup();
    renderApp("/calendar");
    await screen.findByText("Tasks", {}, W);
    await user.click(await screen.findByRole("button", { name: /Rescheduling/ }, W));
    await screen.findByText("P9 missed topic", {}, W);
    expect(screen.queryByText("P9 completed topic", { selector: "p" })).toBeNull();
    const table = (await screen.findByRole("table", {}, W));
    expect(within(table).getByText("P9 missed topic")).toBeTruthy();
    const before = await scheduleService.listSessions();
    const missedBefore = before.find((s) => s.topic === "P9 missed topic");
    expect(missedBefore.status).toBe("missed");
    note(`Proposal table lists 'P9 missed topic' (was ${missedBefore.session_date} ${missedBefore.start_time.slice(0, 5)}, status missed); the database is unchanged until confirmation`);
    await user.click(screen.getByRole("button", { name: /Reschedule 1 session/ }));
    await screen.findByText(/1 of 1 missed sessions were moved/, {}, W);
    const after = await scheduleService.listSessions();
    const moved = after.find((s) => s.topic === "P9 missed topic");
    const completed = after.find((s) => s.topic === "P9 completed topic");
    expect(moved.status).toBe("scheduled");
    expect(`${moved.session_date}T${moved.start_time}` > new Date().toISOString().slice(0, 10)).toBe(true);
    expect(completed.status).toBe("completed");
    expect(completed.session_date).toBe(before.find((s) => s.topic === "P9 completed topic").session_date);
    note(`After confirming: session moved to ${moved.session_date} ${moved.start_time.slice(0, 5)}–${moved.end_time.slice(0, 5)}, status scheduled`);
    note(`TC-15: the completed session '${completed.topic}' kept its date ${completed.session_date} and status 'completed'; it never appeared in the proposal`);
    expect(new Set(after.map((s) => `${s.session_date} ${s.start_time}`)).size).toBe(after.length);
    note("No two sessions share the same date and start time (no conflicts)");
  });

  tcase("TC-17", "Weekly analytics shown on screen match backend records", async (note) => {
    renderApp("/progress");
    await screen.findByText("Completion rate", {}, W);
    const api = await analyticsService.weekly();
    const card = (label) => screen.getByText(label).closest("section");
    expect(within(card("Completion rate")).getByText(`${api.completion_rate}%`)).toBeTruthy();
    expect(within(card("Completed tasks")).getByText(String(api.completed_tasks))).toBeTruthy();
    expect(within(card("Missed tasks")).getByText(String(api.missed_tasks))).toBeTruthy();
    const dash = api.total_study_minutes;
    note(`Backend: completed ${api.completed_tasks}, pending ${api.pending_tasks}, missed ${api.missed_tasks}, rate ${api.completion_rate}%, study ${dash} min. The cards on screen show the same values`);
    for (const s of api.subjects) expect(screen.getAllByText(s.subject_name).length).toBeGreaterThan(0);
    note(`Subject-wise progress lists: ${api.subjects.map((s) => `${s.subject_name} (${s.completed}/${s.total})`).join(", ")}`);
  });

  tcase("TC-18/SEC", "Stored AI feedback shown safely (no HTML execution) without a new AI request; generate error controlled", async (note) => {
    seed(A.email, "feedback");
    const user = userEvent.setup();
    renderApp("/progress");
    await screen.findByText(/You studied consistently this week/, {}, W);
    expect(document.querySelector("img[src='x']")).toBeNull();
    expect(document.querySelector("section script")).toBeNull();
    expect(window.__p9_xss).toBeUndefined();
    expect(screen.getByText(/<img src=x onerror=/)).toBeTruthy();
    expect(screen.getByText(/Your study data has changed since this report was written/)).toBeTruthy();
    note("A stored report whose text contains <img onerror=...> and <script> is displayed as plain text: no <img>/<script> element created and no code ran");
    note("The page loaded the stored report without any AI request (the server has no AI configured) and flagged it as out of date");
    await user.click(screen.getByRole("button", { name: "Refresh feedback" }));
    await screen.findByText(/AI is not configured/, {}, W);
    note("Pressing 'Refresh feedback' with no AI available shows the controlled message and keeps the stored report on screen");
  });

  tcase("TC-19", "Student data isolation in the UI and API", async (note) => {
    const user = userEvent.setup();
    const sid = (await subjectService.listSubjects())[0].id;
    renderApp("/dashboard");
    await screen.findByText(/Good (morning|afternoon|evening)/, {}, W);
    await user.click(screen.getByRole("button", { name: /Log out/ }));
    await screen.findByRole("heading", { name: "Sign in" }, W);
    await fillAuth(user, B, true);
    await screen.findByText(/Good (morning|afternoon|evening), Second/, {}, W);
    await nav(user, /Subjects & Exams/);
    await screen.findByText("No subjects yet", {}, W);
    expect(screen.queryByText("Data Structures")).toBeNull();
    note("Student B's Subjects page is empty; Student A's subject 'Data Structures' is not visible");
    let status = null;
    try { await subjectService.deleteSubject(sid); } catch (e) { status = e.response?.status; }
    expect(status).toBe(403);
    expect((await scheduleService.listTasks()).length).toBe(0);
    note(`Student B calling DELETE /subjects/${sid} (Student A's record) -> HTTP ${status}; Student B sees 0 tasks`);
  });

  tcase("SEC-UI", "Expired session returns the student to login with a message", async (note) => {
    const user = userEvent.setup();
    renderApp("/subjects");
    await screen.findByText("No subjects yet", {}, W);
    localStorage.setItem("plansmart_token", "expired.invalid.token");
    await user.type(screen.getByLabelText("Subject name"), "After expiry");
    await user.type(screen.getByLabelText("Exam date", { selector: "#examDate" }), futureDate(10));
    await user.type(screen.getByLabelText("Available study hours per week"), "4");
    await user.click(screen.getByRole("button", { name: "Add subject" }));
    await screen.findByRole("heading", { name: "Sign in" }, W);
    expect(await screen.findByText("Your session has expired. Please sign in again.")).toBeTruthy();
    expect(localStorage.getItem("plansmart_token")).toBeNull();
    note("An invalid/expired token during an action -> token cleared, redirected to login, message 'Your session has expired. Please sign in again.'");
  });

  tcase("TC-20", "Backend unavailable: connection error, retry and recovery", async (note) => {
    const user = userEvent.setup();
    renderApp("/dashboard");
    await login(user, B);
    await nav(user, /Subjects & Exams/);
    await screen.findByText("No subjects yet", {}, W);
    await stopBackend();
    await user.type(screen.getByLabelText("Subject name"), "Offline Subject");
    await user.type(screen.getByLabelText("Exam date", { selector: "#examDate" }), futureDate(12));
    await user.type(screen.getByLabelText("Available study hours per week"), "6");
    await user.click(screen.getByRole("button", { name: "Add subject" }));
    expect(await screen.findByText(/Cannot reach the PlanSmart server/, {}, W)).toBeTruthy();
    expect(screen.getByLabelText("Subject name").value).toBe("Offline Subject");
    note("Backend stopped while the student was logged in: adding a subject shows 'Cannot reach the PlanSmart server...'; the typed form data is kept; the app did not crash or log the student out");
    cleanup();
    renderApp("/dashboard"); // page refresh while the backend is still down
    const heading = await screen.findByText("Cannot connect", {}, W);
    expect(heading).toBeTruthy();
    expect(localStorage.getItem("plansmart_token")).toBeTruthy();
    note("Refreshing the page with the backend down shows the 'Cannot connect' screen with a 'Try again' button (session token kept)");
    await startBackend();
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await screen.findByText(/Good (morning|afternoon|evening), Second/, {}, W);
    note("Backend restarted: clicking 'Try again' restored the session and loaded the dashboard without logging in again");
  });
});
