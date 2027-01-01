import { ClipboardCheck } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingBlock, PageHeader, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { useAction, useLoad } from "../../lib/useAsync";
import { QUIZ_LEVELS } from "../evidence";
import QuizRunner from "../QuizRunner";
import { useWorkspace } from "../WorkspaceContext";

export default function Practice() {
  const { status } = useWorkspace();
  const [params] = useSearchParams();
  const map = useLoad(api.evidenceMap);
  const quiz = useAction(api.createQuiz);
  const [topic, setTopic] = useState(params.get("topic") ?? "");
  const [count, setCount] = useState("5");
  const [method, setMethod] = useState("notes");
  const topics = (map.data?.topics ?? []).filter((t) => t.can_quiz);
  const submit = (event) => {
    event.preventDefault();
    quiz.run({ topic: topic || null, count: Number(count), use_ai: method === "gemini" });
  };

  return (
    <>
      <PageHeader title="Assessments" description="Practise with questions made from your own notes. Every answer comes with the sentence that proves it." />
      {map.error ? <ErrorState error={map.error} onRetry={map.reload} /> : (
        <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[320px_minmax(0,1fr)]">
          <Card as="form" onSubmit={submit} className="space-y-5">
            <Select label="Topic" value={topic} onChange={(e) => setTopic(e.target.value)} hint="Weak and untested topics are chosen first." options={[{ value: "", label: "Choose for me" }, ...topics.map((t) => ({ value: t.key, label: `${t.title} (${QUIZ_LEVELS[t.quiz.level].label.toLowerCase()})` }))]} />
            <Select label="Questions" value={count} onChange={(e) => setCount(e.target.value)} options={["3", "5", "10"].map((v) => ({ value: v, label: `Up to ${v}` }))} />
            <Select label="Method" value={method} onChange={(e) => setMethod(e.target.value)} hint="“From notes” hides a key phrase in a real sentence. Gemini writes new questions." options={[{ value: "notes", label: "From notes, without AI" }, { value: "gemini", label: status.data?.ai_configured ? "Written by Gemini" : "Written by Gemini (not set up)", disabled: !status.data?.ai_configured }]} />
            <Button type="submit" className="w-full" loading={quiz.loading}>{quiz.data ? "New quiz" : "Start quiz"}</Button>
          </Card>
          <Card as="section" aria-label="Quiz">
            {quiz.loading && <LoadingBlock label="Making your quiz" rows={5} />}
            {quiz.error && <ErrorState error={quiz.error} />}
            {quiz.data && <><Badge tone="accent" className="mb-5">{quiz.data.mode === "gemini" ? "Written by Gemini" : "Made from your notes"}</Badge><QuizRunner key={quiz.data.id} quiz={quiz.data} onDone={map.reload} /></>}
            {!quiz.loading && !quiz.error && !quiz.data && <EmptyState icon={ClipboardCheck} title="Ready when you are">{map.data && !topics.length ? "Add a syllabus and notes first, so there is something to ask about." : "Choose a topic, or let the app pick what you need most."}</EmptyState>}
          </Card>
        </div>
      )}
    </>
  );
}
