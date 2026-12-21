import { PageHeader } from "../components/ui.jsx";
import ProgressAnalytics from "../modules/ProgressAnalytics.jsx";

export default function ProgressPage() {
  return (
    <>
      <PageHeader title="Progress & AI Feedback" description="See how your study time, tasks and subjects are progressing." />
      <ProgressAnalytics />
    </>
  );
}
