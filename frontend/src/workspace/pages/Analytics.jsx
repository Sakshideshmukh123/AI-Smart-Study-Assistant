import { Badge, Button, Card, DataTable, ErrorState, LoadingBlock, PageHeader } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useLoad } from "../../lib/useAsync";
import { PercentBars, ScoreChart } from "../charts";
import { QUIZ_LEVELS } from "../evidence";
import { useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const Section = ({ title, note, className, children }) => <Card as="section" aria-label={title} className={className}><h2 className="text-lg">{title}</h2>{note && <p className="mt-1 text-sm text-muted">{note}</p>}<div className="mt-4">{children}</div></Card>;
const None = ({ children }) => <p className="py-6 text-center text-sm text-muted">{children}</p>;

export default function Analytics() {
  const { zone } = useWorkspace();
  const subjectName = useSubjectName();
  const { data, error, reload } = useLoad(api.analytics);
  const header = <PageHeader title="Progress" description="Counted only from the quizzes you finished." actions={<><Button to="/student/assessment-history" variant="secondary">All results</Button><Button to="/student/assessments">Take a quiz</Button></>} />;
  if (error) return <>{header}<ErrorState error={error} onRetry={reload} /></>;
  if (!data) return <>{header}<LoadingBlock label="Loading your progress" rows={6} /></>;

  const scores = data.scores.map((s, i) => ({ number: i + 1, percent: s.percent, title: s.title, detail: `${formatMoment(s.submitted_at, zone, { dateStyle: "medium" })}${s.is_retry ? ", retry" : ""}` }));
  const judged = data.subjects.filter((s) => s.percent !== null);
  const gain = data.improvement && data.improvement.recent - data.improvement.previous;

  return (
    <>
      {header}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <Section title="Quiz scores" note="Your last 50 quizzes, oldest first. Retries are included.">
          {scores.length > 1 ? <ScoreChart data={scores} /> : <None>{scores.length ? `Your first score is ${scores[0].percent}%. Take one more quiz to see a trend.` : "Take a quiz to see your scores."}</None>}
          {data.improvement && <p className="mt-3 text-sm"><strong>{gain > 0 ? "+" : ""}{gain} points</strong> <span className="text-muted">in your last 3 first attempts, compared with the 3 before them.</span></p>}
        </Section>
        <Section title="Subjects" note="Right answers in first attempts. A subject needs at least 3 answers.">
          {judged.length ? <PercentBars data={judged.map((s) => ({ name: s.name, percent: s.percent, detail: `${s.correct} of ${s.answered}` }))} /> : <None>Not enough quiz answers for a subject yet.</None>}
        </Section>
        <Section title="Topics" className="lg:col-span-2" note="Weakest first, so start at the top. A level needs at least 3 answers.">
          {data.topics.length ? (
            <DataTable caption="Accuracy by topic" rowKey="key" rows={data.topics.map((t, key) => ({ ...t, key }))} columns={[
              { key: "title", label: "Topic", render: (t) => <span className="font-medium">{t.title}</span> },
              { key: "subject", label: "Subject", render: (t) => subjectName(t.subject_id) ?? "None" },
              { key: "score", label: "Right answers", render: (t) => `${t.correct} of ${t.answered}` },
              { key: "percent", label: "Accuracy", render: (t) => (t.percent === null ? "Too few answers" : `${t.percent}%`) },
              { key: "level", label: "Level", render: (t) => <Badge tone={QUIZ_LEVELS[t.level].tone}>{QUIZ_LEVELS[t.level].label}</Badge> },
            ]} />
          ) : <None>Topics appear after your first quiz.</None>}
        </Section>
      </div>
    </>
  );
}
