import { PageHeader } from "../components/ui.jsx";
import SubjectManager from "../modules/SubjectManager.jsx";
import ExamManager from "../modules/ExamManager.jsx";

export default function SubjectsPage() {
  return (
    <>
      <PageHeader title="Subjects & Exams" description="Enter your subjects, exam dates, weak topics and available study hours. The planner uses this information." />
      <SubjectManager />
      <ExamManager />
    </>
  );
}
