import { Link, useLocation } from "react-router-dom";
import { Bell, Menu } from "lucide-react";
import { NAV_ITEMS } from "../config/navigation";
import { useAuth } from "../hooks/useAuth.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";

export default function Topbar({ onMenu }) {
  const { pathname } = useLocation();
  const { user } = useAuth();
  const { tasks } = useStudyData();
  const title = NAV_ITEMS.find((n) => n.to === pathname)?.title ?? "PlanSmart";
  const missed = tasks.filter((t) => t.status === "missed").length;
  const initials = user.name
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <header className="flex h-16 shrink-0 items-center justify-between border-b border-line bg-white px-4 sm:px-6">
      <div className="flex items-center gap-3">
        <button onClick={onMenu} className="rounded-md p-2 hover:bg-canvas lg:hidden" aria-label="Open menu">
          <Menu size={20} />
        </button>
        <h1 className="text-base font-semibold">{title}</h1>
      </div>
      <div className="flex items-center gap-4">
        <Link
          to="/calendar"
          className="relative rounded-md p-2 hover:bg-canvas"
          aria-label={`Notifications: ${missed} missed sessions`}
          title={`${missed} missed sessions`}
        >
          <Bell size={20} />
          {missed > 0 && (
            <span className="absolute right-0.5 top-0.5 flex h-4 min-w-4 items-center justify-center rounded-full bg-danger px-1 text-[10px] font-semibold text-white">
              {missed}
            </span>
          )}
        </Link>
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 items-center justify-center rounded-full bg-brand-100 text-sm font-semibold text-brand-700">
            {initials}
          </div>
          <div className="hidden leading-tight sm:block">
            <p className="text-sm font-medium">{user.name}</p>
            <p className="text-xs text-muted">{user.email}</p>
          </div>
        </div>
      </div>
    </header>
  );
}
