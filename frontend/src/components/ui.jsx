import { AlertCircle, CheckCircle2, Info, Loader2 } from "lucide-react";

const cx = (...a) => a.filter(Boolean).join(" ");

export function Card({ className = "", children }) {
  return <section className={cx("rounded-md border border-line bg-white", className)}>{children}</section>;
}

export function CardHeader({ title, description, action }) {
  return (
    <div className="flex items-start justify-between gap-3 border-b border-line px-5 py-4">
      <div>
        <h2 className="text-[15px] font-semibold">{title}</h2>
        {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
      </div>
      {action}
    </div>
  );
}

export const CardBody = ({ className = "", children }) => (
  <div className={cx("p-5", className)}>{children}</div>
);

const BUTTONS = {
  primary: "bg-brand-600 text-white hover:bg-brand-700 border-transparent",
  secondary: "bg-white text-ink border-line hover:bg-canvas",
  danger: "bg-white text-danger border-line hover:bg-red-50",
};

export function Button({ variant = "primary", size = "md", className = "", loading = false, children, disabled, ...props }) {
  return (
    <button
      disabled={disabled || loading}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-md border font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50",
        size === "sm" ? "px-3 py-1.5 text-sm" : "px-4 py-2 text-sm",
        BUTTONS[variant],
        className
      )}
      {...props}
    >
      {loading && <Loader2 size={16} className="animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Spinner({ label = "Loading..." }) {
  return (
    <div role="status" className="flex items-center justify-center gap-2 px-6 py-10 text-sm text-muted">
      <Loader2 size={18} className="animate-spin" aria-hidden="true" />
      {label}
    </div>
  );
}

export function ErrorState({ message, onRetry, title = "Something went wrong" }) {
  return (
    <div role="alert" className="px-6 py-10 text-center">
      <p className="font-medium">{title}</p>
      <p className="mx-auto mt-1 max-w-md text-sm text-muted">{message}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}

const inputCls =
  "block w-full rounded-md border bg-white px-3 py-2 text-sm placeholder:text-slate-400 focus:border-brand-600 focus:outline-none focus:ring-2 focus:ring-brand-600/20";

function Field({ id, label, error, hint, children }) {
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">
        {label}
      </label>
      {children}
      {hint && !error && <p className="mt-1 text-xs text-muted">{hint}</p>}
      {error && (
        <p className="mt-1 text-xs text-danger" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

export function Input({ id, label, error, hint, ...props }) {
  return (
    <Field id={id} label={label} error={error} hint={hint}>
      <input id={id} className={cx(inputCls, error ? "border-danger" : "border-line")} {...props} />
    </Field>
  );
}

export function Select({ id, label, error, hint, children, ...props }) {
  return (
    <Field id={id} label={label} error={error} hint={hint}>
      <select id={id} className={cx(inputCls, error ? "border-danger" : "border-line")} {...props}>
        {children}
      </select>
    </Field>
  );
}

export function Textarea({ id, label, error, hint, ...props }) {
  return (
    <Field id={id} label={label} error={error} hint={hint}>
      <textarea id={id} rows={3} className={cx(inputCls, error ? "border-danger" : "border-line")} {...props} />
    </Field>
  );
}

const ALERTS = {
  success: { cls: "border-brand-100 bg-brand-50 text-brand-700", Icon: CheckCircle2 },
  error: { cls: "border-red-200 bg-red-50 text-danger", Icon: AlertCircle },
  info: { cls: "border-line bg-canvas text-muted", Icon: Info },
};

export function Alert({ type = "info", children }) {
  const { cls, Icon } = ALERTS[type];
  return (
    <div role={type === "error" ? "alert" : "status"} className={cx("flex items-start gap-2 rounded-md border px-3 py-2.5 text-sm", cls)}>
      <Icon size={16} className="mt-0.5 shrink-0" />
      <div>{children}</div>
    </div>
  );
}

export const STATUS = {
  completed: { label: "Completed", cls: "bg-brand-50 text-brand-700", color: "#0f6b63" },
  pending: { label: "Pending", cls: "bg-blue-50 text-pending", color: "#3b5b8c" },
  missed: { label: "Missed", cls: "bg-red-50 text-danger", color: "#b42318" },
};

export function Badge({ status }) {
  const s = STATUS[status];
  return <span className={cx("inline-block rounded px-2 py-0.5 text-xs font-medium", s.cls)}>{s.label}</span>;
}

export function EmptyState({ title, message, action }) {
  return (
    <div className="px-6 py-10 text-center">
      <p className="font-medium">{title}</p>
      <p className="mx-auto mt-1 max-w-sm text-sm text-muted">{message}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ProgressBar({ value, max = 100, label }) {
  const pct = max > 0 ? Math.min(100, Math.round((value / max) * 100)) : 0;
  return (
    <div
      role="progressbar"
      aria-label={label}
      aria-valuenow={pct}
      aria-valuemin={0}
      aria-valuemax={100}
      className="h-2 w-full overflow-hidden rounded-full bg-canvas"
    >
      <div className="h-full rounded-full bg-brand-600" style={{ width: `${pct}%` }} />
    </div>
  );
}

export function PageHeader({ title, description, actions }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-3">
      <div>
        <h1 className="text-xl font-semibold">{title}</h1>
        {description && <p className="mt-1 max-w-2xl text-sm text-muted">{description}</p>}
      </div>
      {actions}
    </div>
  );
}

export function StatCard({ label, value, hint }) {
  return (
    <Card className="px-5 py-4">
      <p className="text-sm text-muted">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </Card>
  );
}
