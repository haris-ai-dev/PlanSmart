import { useState } from "react";
import { Alert, Button, Card, CardBody, CardHeader, EmptyState, ErrorState, Spinner } from "../components/ui.jsx";
import useAsync from "../hooks/useAsync.js";
import * as analyticsService from "../services/analyticsService.js";
import { getErrorMessage } from "../services/errors.js";

function List({ title, items }) {
  return (
    <div>
      <h3 className="mb-2 text-sm font-semibold">{title}</h3>
      <ul className="space-y-2 text-sm">
        {items.map((x) => (
          <li key={x} className="border-l-2 border-brand-600 pl-3">
            {x}
          </li>
        ))}
      </ul>
    </div>
  );
}

/** Weekly AI report. Stored reports load without any AI request; generating is always an explicit action. */
export default function FeedbackPanel({ weekOf }) {
  const stored = useAsync(() => analyticsService.storedFeedback(weekOf), [weekOf]);
  const [generated, setGenerated] = useState({ weekOf: null, data: null });
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState(null);

  const feedback = generated.weekOf === weekOf ? generated.data : stored.data;

  const generate = async (refresh) => {
    if (generating) return;
    setGenerating(true);
    setError(null);
    try {
      setGenerated({ weekOf, data: await analyticsService.generateFeedback(weekOf, refresh) });
    } catch (err) {
      setError(getErrorMessage(err, "The AI feedback could not be generated."));
    } finally {
      setGenerating(false);
    }
  };

  const report = feedback?.report;
  return (
    <Card>
      <CardHeader
        title="Weekly AI feedback"
        description={feedback ? `Generated with ${feedback.provider}` : "Personalised recommendations based on your recorded study activity."}
        action={
          report && (
            <Button size="sm" variant="secondary" loading={generating} onClick={() => generate(true)}>
              Refresh feedback
            </Button>
          )
        }
      />
      {stored.loading && !feedback ? (
        <Spinner label="Loading feedback..." />
      ) : stored.error && !feedback ? (
        <ErrorState message={stored.error} onRetry={stored.reload} />
      ) : !report ? (
        <div>
          <EmptyState
            title="No feedback for this week yet"
            message="Generate a report to get a summary of your week, strengths, improvement areas and next steps."
            action={
              <Button loading={generating} onClick={() => generate(false)}>
                {generating ? "Generating with AI..." : error ? "Try again" : "Generate weekly feedback"}
              </Button>
            }
          />
          {error && (
            <div className="px-5 pb-5">
              <Alert type="error">{error}</Alert>
            </div>
          )}
        </div>
      ) : (
        <CardBody className="space-y-5">
          {error && <Alert type="error">{error}</Alert>}
          {feedback.stale && <Alert type="info">Your study data has changed since this report was written. Select Refresh feedback for an updated report.</Alert>}
          <p className="text-sm">{report.weekly_summary}</p>
          <p className="text-sm text-muted">{report.productivity_analysis}</p>
          <div className="grid gap-5 md:grid-cols-2">
            <List title="Strengths" items={report.strengths} />
            <List title="Areas to improve" items={report.improvement_areas} />
          </div>
          {report.subject_feedback.length > 0 && (
            <div>
              <h3 className="mb-2 text-sm font-semibold">Subject feedback</h3>
              <ul className="divide-y divide-line rounded-md border border-line text-sm">
                {report.subject_feedback.map((s) => (
                  <li key={s.subject_name} className="px-3 py-2.5">
                    <span className="font-medium">{s.subject_name}: </span>
                    {s.feedback}
                  </li>
                ))}
              </ul>
            </div>
          )}
          <List title="Recommendations for next week" items={report.recommendations} />
        </CardBody>
      )}
    </Card>
  );
}
