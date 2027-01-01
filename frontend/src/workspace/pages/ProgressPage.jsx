import { BarChart3 } from "lucide-react";
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Button, Card, DataTable, EmptyState, ErrorState, LoadingBlock, PageHeader } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/useAsync";
import { QUIZ_LEVELS } from "../evidence";

function ScoreChart({ quizzes }) {
  const data = quizzes.map((q, i) => ({ number: i + 1, score: Math.round((q.correct / q.total) * 100), detail: `${q.correct} of ${q.total}, ${new Date(q.submitted_at).toLocaleDateString()}` }));
  const axis = { tickLine: false, axisLine: { stroke: "var(--line)" }, tick: { fill: "var(--muted)", fontSize: 13 } };
  return (
    <div role="img" aria-label={data.map((d) => `Quiz ${d.number}: ${d.score}%`).join(", ")} className="h-60">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: -12 }} accessibilityLayer={false}>
          <CartesianGrid vertical={false} stroke="var(--line)" />
          <XAxis dataKey="number" tickFormatter={(n) => `Quiz ${n}`} {...axis} />
          <YAxis domain={[0, 100]} ticks={[0, 50, 100]} tickFormatter={(v) => `${v}%`} {...axis} />
          <Tooltip labelFormatter={(n) => `Quiz ${n}`} formatter={(value, _, { payload }) => [`${value}% (${payload.detail})`, "Score"]} contentStyle={{ background: "var(--surface)", border: "1px solid var(--line)", borderRadius: 8 }} labelStyle={{ color: "var(--ink)", fontWeight: 600 }} itemStyle={{ color: "var(--muted)" }} />
          <Line dataKey="score" stroke="var(--chart)" strokeWidth={2} dot={{ r: 4, fill: "var(--chart)", stroke: "var(--surface)", strokeWidth: 2 }} activeDot={{ r: 6 }} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function ProgressPage() {
  const { data, error, reload } = useLoad(api.progress);
  let content;
  if (error) content = <ErrorState error={error} onRetry={reload} />;
  else if (!data) content = <Card><LoadingBlock label="Loading your results" /></Card>;
  else if (!data.quizzes.length) content = <Card><EmptyState icon={BarChart3} title="No results yet" action={<Button to="/student/assessments">Take a quiz</Button>}>Charts appear after your first quiz. Only real scores are shown here.</EmptyState></Card>;
  else
    content = (
      <div className="grid grid-cols-1 gap-6">
        <Card><h2 className="mb-4 text-lg">Quiz scores</h2><ScoreChart quizzes={data.quizzes} /></Card>
        <Card>
          <h2 className="text-lg">Topics, weakest first</h2>
          <p className="mt-1 mb-3 text-sm text-muted">Based on your last 10 answers for each topic. A level needs at least 3 answers.</p>
          <DataTable caption="Results by topic" rowKey="title" rows={data.topics} columns={[
            { key: "title", label: "Topic", render: (t) => <span className="font-medium">{t.title}</span> },
            { key: "score", label: "Right answers", render: (t) => `${t.correct} of ${t.answered}` },
            { key: "level", label: "Level", render: (t) => <Badge tone={QUIZ_LEVELS[t.level].tone}>{QUIZ_LEVELS[t.level].label}</Badge> },
          ]} />
        </Card>
      </div>
    );
  return <><PageHeader title="Performance Analytics" description="Your quiz results over time, and the topics that need work." actions={<Button to="/student/assessments" variant="secondary">Take a quiz</Button>} />{content}</>;
}
