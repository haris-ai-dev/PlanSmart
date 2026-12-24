import { useState } from "react";
import { Pencil, Trash2 } from "lucide-react";
import { Alert, Button, Card, CardBody, CardHeader, EmptyState, Input, Textarea } from "../components/ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";
import { getErrorMessage, getFieldErrors } from "../services/errors.js";
import { daysUntil, formatDate, todayISO } from "../utils/dates";

const EMPTY = { name: "", examDate: "", weakTopics: "", hoursPerWeek: "" };

function validate(f) {
  const e = {};
  if (!f.name.trim()) e.name = "Enter the subject name.";
  if (!f.examDate) e.examDate = "Select the exam date.";
  else if (f.examDate < todayISO()) e.examDate = "The exam date cannot be in the past.";
  const h = Number(f.hoursPerWeek);
  if (!f.hoursPerWeek || h < 1 || h > 60) e.hoursPerWeek = "Enter a number of hours between 1 and 60.";
  return e;
}

export default function SubjectManager() {
  const { subjects, addSubject, updateSubject, deleteSubject } = useStudyData();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [editingId, setEditingId] = useState(null);
  const [confirmId, setConfirmId] = useState(null);
  const [message, setMessage] = useState(null);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const set = (key) => (e) => setForm({ ...form, [key]: e.target.value });

  const reset = () => {
    setForm(EMPTY);
    setErrors({});
    setEditingId(null);
  };

  const submit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    const found = validate(form);
    setErrors(found);
    if (Object.keys(found).length) {
      setMessage({ type: "error", text: "Fix the highlighted fields and try again." });
      return;
    }
    const data = { ...form, name: form.name.trim() };
    setSubmitting(true);
    try {
      if (editingId) {
        await updateSubject(editingId, data);
        setMessage({ type: "success", text: `${data.name} updated.` });
      } else {
        await addSubject(data);
        setMessage({ type: "success", text: `${data.name} added.` });
      }
      reset();
    } catch (err) {
      setErrors(getFieldErrors(err, { name: "name", exam_date: "examDate", hours_per_week: "hoursPerWeek" }));
      setMessage({ type: "error", text: getErrorMessage(err) });
    } finally {
      setSubmitting(false);
    }
  };

  const edit = (s) => {
    setEditingId(s.id);
    setForm({ name: s.name, examDate: s.examDate ?? "", weakTopics: s.weakTopics, hoursPerWeek: String(s.hoursPerWeek) });
    setErrors({});
    setMessage(null);
  };

  const remove = async (s) => {
    setDeletingId(s.id);
    try {
      await deleteSubject(s.id);
      setConfirmId(null);
      if (editingId === s.id) reset();
      setMessage({ type: "success", text: `${s.name} deleted.` });
    } catch (err) {
      setMessage({ type: "error", text: getErrorMessage(err) });
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <Card className="self-start lg:col-span-1">
        <CardHeader title={editingId ? "Edit subject" : "Add subject"} />
        <CardBody>
          <form onSubmit={submit} noValidate className="space-y-4">
            <Input id="name" label="Subject name" value={form.name} onChange={set("name")} error={errors.name} placeholder="e.g. Operating Systems" />
            <Input id="examDate" type="date" label="Exam date" value={form.examDate} onChange={set("examDate")} error={errors.examDate} />
            <Textarea id="weakTopics" label="Weak topics" value={form.weakTopics} onChange={set("weakTopics")} hint="Separate topics with commas." placeholder="e.g. Scheduling, Deadlocks" />
            <Input id="hoursPerWeek" type="number" min="1" max="60" label="Available study hours per week" value={form.hoursPerWeek} onChange={set("hoursPerWeek")} error={errors.hoursPerWeek} />
            {message && <Alert type={message.type}>{message.text}</Alert>}
            <div className="flex gap-2">
              <Button type="submit" loading={submitting}>{editingId ? "Save changes" : "Add subject"}</Button>
              {editingId && (
                <Button type="button" variant="secondary" onClick={reset}>
                  Cancel
                </Button>
              )}
            </div>
          </form>
        </CardBody>
      </Card>

      <Card className="lg:col-span-2">
        <CardHeader title="Your subjects" description={`${subjects.length} subject${subjects.length === 1 ? "" : "s"} added`} />
        {subjects.length === 0 ? (
          <EmptyState title="No subjects yet" message="Add your first subject with its exam date so the planner can schedule your study time." />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="border-b border-line text-muted">
                <tr>
                  <th className="px-5 py-3 font-medium">Subject</th>
                  <th className="px-3 py-3 font-medium">Exam date</th>
                  <th className="px-3 py-3 font-medium">Weak topics</th>
                  <th className="px-3 py-3 font-medium">Hours/week</th>
                  <th className="px-5 py-3 text-right font-medium">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line">
                {subjects.map((s) => (
                  <tr key={s.id}>
                    <td className="px-5 py-3 font-medium">{s.name}</td>
                    <td className="px-3 py-3">
                      {formatDate(s.examDate)}
                      <span className="block text-xs text-muted">{daysUntil(s.examDate)} days left</span>
                    </td>
                    <td className="px-3 py-3 text-muted">{s.weakTopics || "None added"}</td>
                    <td className="px-3 py-3">{s.hoursPerWeek}</td>
                    <td className="px-5 py-3">
                      <div className="flex justify-end gap-2">
                        {confirmId === s.id ? (
                          <>
                            <Button size="sm" variant="danger" loading={deletingId === s.id} onClick={() => remove(s)}>
                              Confirm delete
                            </Button>
                            <Button size="sm" variant="secondary" disabled={deletingId === s.id} onClick={() => setConfirmId(null)}>
                              Cancel
                            </Button>
                          </>
                        ) : (
                          <>
                            <Button size="sm" variant="secondary" onClick={() => edit(s)} aria-label={`Edit ${s.name}`}>
                              <Pencil size={14} /> Edit
                            </Button>
                            <Button size="sm" variant="secondary" onClick={() => setConfirmId(s.id)} aria-label={`Delete ${s.name}`}>
                              <Trash2 size={14} /> Delete
                            </Button>
                          </>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
