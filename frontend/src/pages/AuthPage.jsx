import { useState } from "react";
import { Navigate, useNavigate } from "react-router-dom";
import { Alert, Button, Input } from "../components/ui.jsx";
import { useAuth } from "../hooks/useAuth.jsx";
import { getErrorMessage, getFieldErrors } from "../services/errors.js";

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
const FIELDS = { name: "name", email: "email", password: "password" };

export default function AuthPage() {
  const { user, notice, login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ name: "", email: "", password: "" });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState(null);
  const [submitting, setSubmitting] = useState(false);

  if (user) return <Navigate to="/dashboard" replace />;

  const isRegister = mode === "register";
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });
  const switchMode = () => {
    setMode(isRegister ? "login" : "register");
    setErrors({});
    setFormError(null);
  };

  const submit = async (e) => {
    e.preventDefault();
    if (submitting) return;
    const found = {};
    if (isRegister && form.name.trim().length < 2) found.name = "Enter your full name.";
    if (!EMAIL.test(form.email.trim())) found.email = "Enter a valid email address.";
    if (isRegister) {
      if (form.password.length < 8) found.password = "Use at least 8 characters.";
      else if (!/[A-Za-z]/.test(form.password) || !/\d/.test(form.password)) found.password = "Include at least one letter and one number.";
    } else if (!form.password) found.password = "Enter your password.";
    setErrors(found);
    setFormError(null);
    if (Object.keys(found).length) return;

    setSubmitting(true);
    try {
      const payload = { email: form.email.trim(), password: form.password };
      if (isRegister) await register({ ...payload, name: form.name.trim() });
      else await login(payload);
      navigate("/dashboard", { replace: true });
    } catch (err) {
      const fieldErrs = getFieldErrors(err, FIELDS);
      setErrors(fieldErrs);
      setFormError(Object.keys(fieldErrs).length ? "Please correct the highlighted fields." : getErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      <div className="hidden flex-col justify-between bg-ink p-12 text-slate-300 lg:flex">
        <span className="text-xl font-semibold text-white">PlanSmart</span>
        <div>
          <h1 className="max-w-md text-3xl font-semibold leading-tight text-white">Plan your exams. Keep your pace.</h1>
          <ul className="mt-6 max-w-md space-y-3 text-sm">
            <li>Enter subjects, exam dates and weak topics once.</li>
            <li>Get an AI-generated timetable and see it on your calendar.</li>
            <li>Study in focused sessions and review your progress.</li>
          </ul>
        </div>
        <p className="text-xs text-slate-400">AI Study Planner and Productivity Coach</p>
      </div>

      <div className="flex items-center justify-center p-6">
        <form onSubmit={submit} noValidate className="w-full max-w-sm space-y-4">
          <div>
            <h2 className="text-2xl font-semibold">{isRegister ? "Create your account" : "Sign in"}</h2>
            <p className="mt-1 text-sm text-muted">{isRegister ? "Register to start planning your studies." : "Use your PlanSmart student account."}</p>
          </div>
          {notice && !formError && <Alert type="info">{notice}</Alert>}
          {isRegister && <Input id="name" label="Full name" value={form.name} onChange={set("name")} error={errors.name} autoComplete="name" />}
          <Input id="email" type="email" label="Email" value={form.email} onChange={set("email")} error={errors.email} autoComplete="email" />
          <Input
            id="password"
            type="password"
            label="Password"
            value={form.password}
            onChange={set("password")}
            error={errors.password}
            hint={isRegister ? "At least 8 characters, with a letter and a number." : undefined}
            autoComplete={isRegister ? "new-password" : "current-password"}
          />
          {formError && <Alert type="error">{formError}</Alert>}
          <Button type="submit" className="w-full" loading={submitting}>
            {isRegister ? "Create account" : "Sign in"}
          </Button>
          <p className="text-center text-sm text-muted">
            {isRegister ? "Already registered?" : "New to PlanSmart?"}{" "}
            <button type="button" onClick={switchMode} className="font-medium text-brand-700 underline">
              {isRegister ? "Sign in" : "Create an account"}
            </button>
          </p>
        </form>
      </div>
    </div>
  );
}
