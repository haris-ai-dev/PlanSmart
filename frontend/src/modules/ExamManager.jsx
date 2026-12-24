import { useState } from "react";
import { Trash2 } from "lucide-react";
import { Alert, Button, Card, CardBody, CardHeader, EmptyState, Input, Select } from "../components/ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { getErrorMessage, getFieldErrors } from "../services/errors.js";
import { daysUntil, formatDate, todayISO } from "../utils/dates";

const EMPTY = { subjectId: "", title: "Midterm", examDate: "", notes: "" };

export default function ExamManager() {
  const { subjects, exams, addExam, deleteExam, getSubject } = useStudyData();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [message, setMessage] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    const found = {};
    if (!form.subjectId) found.subjectId = "Select a subject.";
    if (!form.title.trim()) found.title = "Enter an exam title.";
    if (!form.examDate) found.examDate = "Select the exam date.";
    else if (form.examDate < todayISO()) found.examDate = "The exam date cannot be in the past.";
    setErrors(found);
    if (Object.keys(found).length) return;

    setSubmitting(true);
    try {
      await addExam({ ...form, title: form.title.trim() });
      setMessage({ type: "success", text: "Exam added." });
      setForm(EMPTY);
    } catch (err) {
      setErrors(getFieldErrors(err, { exam_date: "examDate", title: "title", subject_id: "subjectId" }));
      setMessage({ type: "error", text: getErrorMessage(err) });
    } finally {
      setSubmitting(false);
    }
  };

  const remove = async (exam) => {
    setDeletingId(exam.id);
    try {
      await deleteExam(exam.id);
      setMessage({ type: "success", text: "Exam deleted." });
    } catch (err) {
      setMessage({ type: "error", text: getErrorMessage(err) });
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="mt-6 grid gap-6 lg:grid-cols-3">
      <Card className="self-start lg:col-span-1">
        <CardHeader title="Add exam" description="Add midterms, quizzes or extra exams for a subject." />
        <CardBody>
          <form onSubmit={submit} noValidate className="space-y-4">
            <Select id="examSubject" label="Subject" value={form.subjectId} onChange={set("subjectId")} error={errors.subjectId} disabled={subjects.length === 0}>
              <option value="">Select a subject</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </Select>
            <Input id="examTitle" label="Exam title" value={form.title} onChange={set("title")} error={errors.title} />
            <Input id="examDateField" type="date" label="Exam date" value={form.examDate} onChange={set("examDate")} error={errors.examDate} />
            <Input id="examNotes" label="Notes (optional)" value={form.notes} onChange={set("notes")} />
            {message && <Alert type={message.type}>{message.text}</Alert>}
            <Button type="submit" loading={submitting} disabled={subjects.length === 0}>
              Add exam
            </Button>
          </form>
        </CardBody>
      </Card>

      <Card className="lg:col-span-2">
        <CardHeader title="Examination schedule" description={`${exams.length} exam${exams.length === 1 ? "" : "s"} recorded`} />
        {exams.length === 0 ? (
          <EmptyState title="No exams yet" message="Exams you add here, and exam dates entered with a subject, appear in this list." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[520px] text-left text-sm">
              <thead className="border-b border-line text-muted">
                <tr>
                  <th className="px-5 py-3 font-medium">Subject</th>
                  <th className="px-3 py-3 font-medium">Exam</th>
                  <th className="px-3 py-3 font-medium">Date</th>
                  <th className="px-5 py-3 text-right font-medium">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {exams.map((x) => {
                  const left = daysUntil(x.examDate);
                  return (
                    <tr key={x.id}>
                      <td className="px-5 py-3 font-medium">{getSubject(x.subjectId)?.name}</td>
                      <td className="px-3 py-3">{x.title}</td>
                      <td className="px-3 py-3">
                        {formatDate(x.examDate)}
                        <span className="block text-xs text-muted">{left < 0 ? "Completed" : left === 0 ? "Today" : `${left} days left`}</span>
                      </td>
                      <td className="px-5 py-3 text-right">
                        <Button size="sm" variant="secondary" loading={deletingId === x.id} onClick={() => remove(x)} aria-label={`Delete ${x.title}`}>
                          <Trash2 size={14} /> Delete
                        </Button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
