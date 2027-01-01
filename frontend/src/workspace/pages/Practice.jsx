import { ClipboardCheck, RotateCcw } from "lucide-react";
import { useCallback, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, DataTable, EmptyState, ErrorState, LoadingBlock, PageHeader, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useAction, useLoad } from "../../lib/useAsync";
import { QUIZ_LEVELS } from "../evidence";
import { Pagination, SubjectSelect, useSubjectName } from "../forms";
import { QuizCard } from "../QuizRunner";
import { useWorkspace } from "../WorkspaceContext";

export default function Practice() {
  const { status, documents, zone } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const subjectName = useSubjectName();
  const [subject, setSubject] = useState(params.get("subject") ?? "");
  const map = useLoad(useCallback(() => api.evidenceMap(subject), [subject]));
  const [page, setPage] = useState(1);
  const saved = useLoad(useCallback(() => api.assessments({ page, page_size: 8 }), [page]));
  const [open, setOpen] = useState(null);
  const make = useAction(async (request) => {
    const quiz = await api.createQuiz(request);
    setOpen(quiz);
    saved.reload();
  });
  const [topic, setTopic] = useState(params.get("topic") ?? "");
  const topics = (map.data?.topics ?? []).filter((t) => t.can_quiz);
  const submit = (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setOpen(null);
    setParams({}, { replace: true });
    make.run({ topic: topic || null, count: Number(form.get("count")), use_ai: form.get("method") === "gemini", subject_id: subject || null, document_id: form.get("document") || null });
  };
  const start = (quiz) => { setOpen(quiz); window.scrollTo({ top: 0 }); };
  const notes = (documents.data ?? []).filter((d) => d.category === "notes" && d.status === "ready" && (!subject || d.subject_id === subject));

  return (
    <>
      <PageHeader title="Quizzes" description="Questions made from your own notes. Every answer comes with the sentence that proves it." actions={<Button to="/student/assessment-history" variant="secondary">All results</Button>} />
      {map.error ? <ErrorState error={map.error} onRetry={map.reload} /> : (
        <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[320px_minmax(0,1fr)]">
          <Card as="form" onSubmit={submit} className="space-y-5">
            <SubjectSelect empty="All subjects" value={subject} onChange={(e) => { setSubject(e.target.value); setTopic(""); }} />
            <Select label="Topic" value={topic} onChange={(e) => setTopic(e.target.value)} hint="Weak and untested topics are chosen first." options={[{ value: "", label: "Choose for me" }, ...topics.map((t) => ({ value: t.key, label: `${t.title} (${QUIZ_LEVELS[t.quiz.level].label.toLowerCase()})` }))]} />
            <Select label="Notes to use" name="document" options={[{ value: "", label: "All notes" }, ...notes.map((d) => ({ value: d.id, label: d.filename }))]} />
            <Select label="Questions" name="count" defaultValue="5" options={["3", "5", "10", "15"].map((v) => ({ value: v, label: `Up to ${v}` }))} />
            <Select label="Method" name="method" hint="“From notes” hides a key phrase in a real sentence. Gemini writes new questions." options={[{ value: "notes", label: "From notes, without AI" }, { value: "gemini", label: status.data?.ai_configured ? "Written by Gemini" : "Written by Gemini (not set up)", disabled: !status.data?.ai_configured }]} />
            <Button type="submit" className="w-full" loading={make.loading}>{open ? "New quiz" : "Start quiz"}</Button>
          </Card>
          {open ? <QuizCard quiz={open} onDone={() => { map.reload(); saved.reload(); }} /> : (
            <Card as="section" aria-label="Quiz">
              {make.loading && <LoadingBlock label="Making your quiz" rows={5} />}
              {make.error && <ErrorState error={make.error} />}
              {!make.loading && !make.error && <EmptyState icon={ClipboardCheck} title="Ready when you are" action={map.data && !topics.length && <Button to="/student/knowledge-library">Add documents</Button>}>{map.data && !topics.length ? "Upload notes for this subject first, so there is something to ask about." : "Choose a subject and topic, or let the app pick what you need most."}</EmptyState>}
            </Card>
          )}
        </div>
      )}
      <Card className="mt-6">
        <h2 className="mb-3 text-lg">Your quizzes</h2>
        {saved.error ? <ErrorState error={saved.error} onRetry={saved.reload} /> : !saved.data ? <LoadingBlock label="Loading your quizzes" /> : !saved.data.total ? <p className="text-sm text-muted">Quizzes you make are listed here, so you can try them again.</p> : (
          <>
            <DataTable caption="Your quizzes" rows={saved.data.items} columns={[
              { key: "title", label: "Quiz", render: (q) => <span className="font-medium">{q.title}</span> },
              { key: "subject", label: "Subject", render: (q) => subjectName(q.subject_id) ?? "None" },
              { key: "created_at", label: "Made", render: (q) => formatMoment(q.created_at, zone, { dateStyle: "medium" }) },
              { key: "total_questions", label: "Questions" },
              { key: "best", label: "Best score", render: (q) => (q.in_progress ? <Badge tone="warning">In progress</Badge> : q.best_percent === null ? "Not taken" : `${q.best_percent}%`) },
              { key: "actions", label: "Actions", render: (q) => <Button variant="secondary" size="sm" aria-label={`${q.in_progress ? "Continue" : q.attempts ? "Retry" : "Start"} ${q.title}`} onClick={() => start(q)}>{q.attempts > 0 && !q.in_progress && <RotateCcw aria-hidden className="size-4" />}{q.in_progress ? "Continue" : q.attempts ? "Retry" : "Start"}</Button> },
            ]} />
            <Pagination data={saved.data} onPage={setPage} />
          </>
        )}
      </Card>
    </>
  );
}
