import {
  LayoutDashboard,
  BookOpen,
  Sparkles,
  CalendarDays,
  Timer,
  BarChart3,
} from "lucide-react";

export const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", title: "Dashboard", icon: LayoutDashboard },
  { to: "/subjects", label: "Subjects & Exams", title: "Subjects & Exams", icon: BookOpen },
  { to: "/planner", label: "AI Study Planner", title: "AI Study Planner", icon: Sparkles },
  { to: "/calendar", label: "Calendar & Tasks", title: "Calendar & Tasks", icon: CalendarDays },
  { to: "/pomodoro", label: "Pomodoro Timer", title: "Pomodoro Timer", icon: Timer },
  { to: "/progress", label: "Progress & Feedback", title: "Progress & AI Feedback", icon: BarChart3 },
];
