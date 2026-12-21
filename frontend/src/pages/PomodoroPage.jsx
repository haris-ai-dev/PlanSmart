import { PageHeader } from "../components/ui.jsx";
import PomodoroTimer from "../modules/PomodoroTimer.jsx";

export default function PomodoroPage() {
  return (
    <>
      <PageHeader title="Pomodoro Timer" description="Work in focused sessions with short breaks." />
      <PomodoroTimer />
    </>
  );
}
