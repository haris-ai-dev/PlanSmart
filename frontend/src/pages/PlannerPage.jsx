import { PageHeader } from "../components/ui.jsx";
import StudyPlanner from "../modules/StudyPlanner.jsx";

export default function PlannerPage() {
  return (
    <>
      <PageHeader title="AI Study Planner" description="Set your preferences, review the proposed timetable and save it to your calendar." />
      <StudyPlanner />
    </>
  );
}
