import { ChevronDown, FileQuestion, Map } from "lucide-react";
import { useCallback, useState } from "react";
import { useOutletContext, useSearchParams } from "react-router";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingBlock, PageHeader, SearchBar, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/useAsync";
import { NOTES, PRIORITIES, QUIZ_LEVELS } from "../evidence";
import { SubjectSelect } from "../forms";

const Place = ({ item }) => <p className="text-muted wrap-anywhere">{item.document.filename}{item.page && `, page ${item.page}`}</p>;

const QuestionList = ({ questions }) => (
  <ul className="space-y-3">{questions.map((q, i) => <li key={i} className="rounded-lg bg-sunken p-3 text-sm leading-6"><p className="font-medium wrap-anywhere">{q.question}</p><Place item={q} /></li>)}</ul>
);

function Topic({ topic, totalPapers, role, subject }) {
  const notes = NOTES[topic.notes_status];
  const priority = PRIORITIES[topic.priority];
  const quiz = QUIZ_LEVELS[topic.quiz.level];
  const student = role === "student";
  return (
    <li>
      <details className="group">
        <summary className={`flex list-none flex-wrap items-center gap-x-4 gap-y-3 px-5 py-4 hover:bg-sunken md:grid ${student ? "md:grid-cols-[minmax(0,1fr)_6.5rem_8rem_8rem_7rem_1.25rem]" : "md:grid-cols-[minmax(0,1fr)_7rem_9rem_9rem_1.25rem]"} [&::-webkit-details-marker]:hidden`}>
          <span className="max-md:w-full"><span className="block font-display font-semibold wrap-anywhere">{topic.title}</span>{topic.unit && <span className="text-sm text-muted">{topic.unit}</span>}</span>
          <span className="text-sm">{totalPapers ? <><strong>{topic.paper_count}</strong> of {totalPapers} papers</> : "No papers yet"}</span>
          <span><Badge tone={notes.tone}>{notes.label}</Badge></span>
          {student && <span><Badge tone={quiz.tone}>{quiz.label}{topic.quiz.answered > 0 && ` ${topic.quiz.correct}/${topic.quiz.answered}`}</Badge></span>}
          <span><Badge tone={priority.tone}>{totalPapers ? priority[role] : "Unknown"}</Badge></span>
          <ChevronDown aria-hidden className="size-5 text-muted transition-transform group-open:rotate-180 max-md:hidden" />
        </summary>
        <div className="grid gap-6 px-5 pt-2 pb-6 md:grid-cols-2">
          <section>
            <h3 className="mb-3 text-sm">Questions in past papers</h3>
            {topic.questions.length ? <QuestionList questions={topic.questions} /> : <p className="text-sm text-muted">Your uploaded papers do not ask about this. It can still appear in the exam.</p>}
          </section>
          <section>
            <h3 className="mb-3 text-sm">Places in the notes</h3>
            {topic.notes.length ? (
              <ul className="space-y-3">{topic.notes.map((n, i) => <li key={i} className="rounded-lg bg-sunken p-3 text-sm leading-6">{n.heading && <p className="font-medium">{n.heading}</p>}<p className="wrap-anywhere">{n.excerpt}</p><Place item={n} /></li>)}</ul>
            ) : <p className="text-sm text-muted">Nothing was found. The notes may be missing, or may use different words.</p>}
            {student && topic.can_quiz && <Button to={`/student/assessments?topic=${encodeURIComponent(topic.key)}${subject && `&subject=${subject}`}`} variant="secondary" size="sm" className="mt-4">Practise this topic</Button>}
          </section>
        </div>
      </details>
    </li>
  );
}

const TEXT = {
  student: { title: "Past Papers", description: "See which topics your past papers ask, whether your notes cover them, and how you did in quizzes. Open a topic to check the proof." },
  faculty: { title: "Syllabus Coverage", description: "See which syllabus topics your question papers test, and which ones the course notes explain. Open a topic to check the proof." },
};

export default function EvidenceMap() {
  const role = useOutletContext();
  const [params, setParams] = useSearchParams();
  const subject = params.get("subject") ?? "";
  const map = useLoad(useCallback(() => (role === "student" ? api.evidenceMap(subject) : api.syllabusCoverage()), [role, subject]));
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState("all");
  const { data } = map;
  const library = `/${role}/${role === "student" ? "knowledge-library" : "library"}`;

  let content;
  if (map.error) content = <ErrorState error={map.error} onRetry={map.reload} />;
  else if (!data) content = <Card><LoadingBlock label="Reading your documents" rows={6} /></Card>;
  else if (!data.topics.length)
    content = (
      <Card>
        <EmptyState icon={Map} title={data.total_syllabi ? "No topics found in the syllabus" : role === "student" && !subject ? "Choose a subject" : "Add a syllabus to begin"} action={<Button to={library}>Add documents</Button>}>
          {data.total_syllabi ? "The map looks for headings such as “Unit 1” or bullet points. Try a syllabus that has them." : role === "student" && !subject ? "Each subject has its own topics. Choose one above, then add its past papers and notes." : "This page starts from your syllabus topics. Then add past papers and notes."}
        </EmptyState>
      </Card>
    );
  else {
    const topics = data.topics.filter((t) => (filter === "all" || t.priority === filter) && `${t.title} ${t.unit}`.toLowerCase().includes(query.trim().toLowerCase()));
    const asked = data.topics.filter((t) => t.paper_count).length;
    const gaps = data.topics.filter((t) => t.priority === "find_notes").length;
    content = (
      <>
        <p className="mb-5 leading-7">
          {data.total_papers ? <>Your {data.total_papers} {data.total_papers === 1 ? "paper asks" : "papers ask"} about <strong>{asked} of {data.topics.length}</strong> syllabus topics. {gaps > 0 && <><strong>{gaps}</strong> of those {gaps === 1 ? "has" : "have"} no matching notes.</>}</> : "Add past papers to see which topics they ask."}
        </p>
        <Card className="p-0!">
          <div className="grid gap-4 border-b border-line p-5 sm:grid-cols-[1fr_220px] sm:items-end">
            <SearchBar label="Search topics" value={query} onChange={(e) => setQuery(e.target.value)} />
            <Select label="Show" value={filter} onChange={(e) => setFilter(e.target.value)} options={[{ value: "all", label: "All topics" }, ...Object.entries(PRIORITIES).map(([value, p]) => ({ value, label: p[role] }))]} />
          </div>
          {topics.length ? <ul aria-label="Syllabus topics" className="divide-y divide-line">{topics.map((t) => <Topic key={`${t.unit}${t.title}`} topic={t} totalPapers={data.total_papers} role={role} subject={subject} />)}</ul> : <EmptyState icon={Map} title="No matching topics">Change the search or the filter.</EmptyState>}
        </Card>
        {data.unmatched_questions.length > 0 && (
          <Card className="mt-6">
            <h2 className="flex items-center gap-2 text-lg"><FileQuestion aria-hidden className="size-5 text-primary" />Questions not linked to a topic ({data.unmatched_questions.length})</h2>
            <p className="mt-2 mb-4 text-sm leading-6 text-muted">They may be outside the syllabus, or use different words from it. Check them yourself.</p>
            <QuestionList questions={data.unmatched_questions} />
          </Card>
        )}
        <p className="mt-6 max-w-3xl text-sm leading-6 text-muted">Topics are matched by shared key words, without AI, so some links can be wrong or missing. This shows what past papers asked. It does not predict the next exam.</p>
      </>
    );
  }
  return <><PageHeader {...TEXT[role]} />{role === "student" && <div className="mb-5 max-w-sm"><SubjectSelect empty="All uploaded syllabi" value={subject} onChange={(e) => setParams(e.target.value ? { subject: e.target.value } : {})} /></div>}{content}</>;
}
