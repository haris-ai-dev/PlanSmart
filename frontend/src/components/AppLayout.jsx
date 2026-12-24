import { useState } from "react";
import { Outlet } from "react-router-dom";
import Sidebar from "./Sidebar.jsx";
import Topbar from "./Topbar.jsx";
import { ErrorState, Spinner } from "./ui.jsx";
import { useStudyData } from "../hooks/useStudyData.jsx";

export default function AppLayout() {
  const [menuOpen, setMenuOpen] = useState(false);
  const { loading, error, subjects, reload } = useStudyData();
  const firstLoad = loading && subjects.length === 0;
  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar open={menuOpen} onClose={() => setMenuOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar onMenu={() => setMenuOpen(true)} />
        <main className="flex-1 overflow-y-auto p-4 sm:p-6">
          <div className="mx-auto max-w-6xl">
            {firstLoad ? (
              <Spinner label="Loading your study data..." />
            ) : error && subjects.length === 0 ? (
              <ErrorState title="Cannot load your data" message={error} onRetry={reload} />
            ) : (
              <Outlet />
            )}
          </div>
        </main>
      </div>
    </div>
  );
}
