import { History } from "lucide-react";
import { useCallback, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, DataTable, EmptyState, ErrorState, LoadingBlock, PageHeader, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMoment, formatSeconds } from "../../lib/dates";
import { useLoad, useSearch } from "../../lib/useAsync";
import { Pagination, SubjectSelect, useSubjectName } from "../forms";
import QuizRunner, { QuizReview } from "../QuizRunner";
import { useWorkspace } from "../WorkspaceContext";

function Attempt({ id, onBack }) {
  const { zone } = useWorkspace();
  const result = useLoad(useCallback(() => api.attemptResults(id), [id]));
  const [view, setView] = useState("all");
  const [retry, setRetry] = useState(false);
  const r = result.data;
  const facts = r && [["Score", `${r.percent}%`], ["Correct", r.correct], ["Incorrect", r.incorrect], ["Not answered", r.unanswered], ["Questions", r.total], ["Time", formatSeconds(r.duration_seconds)]];
  return (
    <>
      <PageHeader title={r?.title ?? "Quiz"} description={r && `Submitted ${formatMoment(r.submitted_at, zone)}${r.is_retry ? ". This was a retry." : ""}`} actions={<><Button variant="secondary" onClick={onBack}>All results</Button>{r && !retry && <Button onClick={() => setRetry(true)}>Retry</Button>}</>} />
      {result.error && <ErrorState error={result.error} onRetry={result.reload} />}
      {!r && !result.error && <LoadingBlock label="Loading the results" rows={5} />}
      {r && (retry ? <Card><QuizRunner quizId={r.id} /></Card> : (
        <Card>
          <dl className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-6">{facts.map(([name, value]) => <div key={name}><dt className="text-sm text-muted">{name}</dt><dd className="font-display text-xl font-semibold">{value}</dd></div>)}</dl>
          <div className="mt-6 max-w-xs"><Select label="Show" value={view} onChange={(e) => setView(e.target.value)} options={[{ value: "all", label: "All questions" }, { value: "mistakes", label: "Only mistakes" }]} /></div>
          <QuizReview result={r} onlyMistakes={view === "mistakes"} />
        </Card>
      ))}
    </>
  );
}

export default function AssessmentHistory() {
  const { zone } = useWorkspace();
  const subjectName = useSubjectName();
  const [params, setParams] = useSearchParams();
  const [filters, setFilters] = useState({ page: 1, page_size: 10 });
  const attempts = useSearch(api.attempts, filters);
  const filter = (name) => (event) => setFilters((old) => ({ ...old, page: 1, [name]: event.target.value }));
  if (params.get("attempt")) return <Attempt key={params.get("attempt")} id={params.get("attempt")} onBack={() => { setParams({}); attempts.reload(); }} />;

  return (
    <>
      <PageHeader title="Quiz Results" description="Every quiz you started, with its answers once it is submitted." actions={<Button to="/student/assessments">Take a quiz</Button>} />
      <Card>
        <div className="mb-4 grid gap-4 sm:grid-cols-2 lg:max-w-xl">
          <SubjectSelect empty="All subjects" value={filters.subject_id ?? ""} onChange={filter("subject_id")} />
          <Select label="Status" value={filters.status ?? ""} onChange={filter("status")} options={[{ value: "", label: "Any status" }, { value: "submitted", label: "Submitted" }, { value: "in_progress", label: "In progress" }]} />
        </div>
        {attempts.error ? <ErrorState error={attempts.error} onRetry={attempts.reload} /> : !attempts.data ? <LoadingBlock label="Loading your attempts" /> : !attempts.data.total ? <EmptyState icon={History} title="No attempts here">{filters.subject_id || filters.status ? "Try other filters." : "Take a quiz and it appears here."}</EmptyState> : (
          <>
            <DataTable caption="Your attempts" rows={attempts.data.items} columns={[
              { key: "title", label: "Quiz", render: (a) => <span className="font-medium">{a.title} {a.is_retry && <Badge>Retry</Badge>}</span> },
              { key: "subject", label: "Subject", render: (a) => subjectName(a.subject_id) ?? "None" },
              { key: "date", label: "Date", render: (a) => formatMoment(a.submitted_at ?? a.started_at, zone) },
              { key: "result", label: "Right / wrong / blank", render: (a) => (a.status === "submitted" ? `${a.correct} / ${a.incorrect} / ${a.unanswered}` : `${a.total} questions`) },
              { key: "percent", label: "Score", render: (a) => (a.status === "submitted" ? `${a.percent}%` : <Badge tone="warning">In progress</Badge>) },
              { key: "time", label: "Time", render: (a) => (a.status === "submitted" ? formatSeconds(a.duration_seconds) : "Open") },
              { key: "actions", label: "Actions", render: (a) => (a.status === "submitted" ? <Button variant="secondary" size="sm" aria-label={`Review ${a.title}`} onClick={() => setParams({ attempt: a.id })}>Review</Button> : <Button to="/student/assessments" variant="secondary" size="sm">Continue</Button>) },
            ]} />
            <Pagination data={attempts.data} onPage={(page) => setFilters({ ...filters, page })} />
          </>
        )}
      </Card>
    </>
  );
}
