import { PageHeader } from "../components/ui.jsx";
import CalendarTasks from "../modules/CalendarTasks.jsx";

export default function CalendarPage() {
  return (
    <>
      <PageHeader title="Calendar & Tasks" description="Track your study sessions by month, week or day, and reschedule anything you missed." />
      <CalendarTasks />
    </>
  );
}
