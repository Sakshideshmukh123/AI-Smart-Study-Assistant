import { FileQuestion } from "lucide-react";
import { useState } from "react";
import { useOutletContext } from "react-router";
import { Badge, Button, Card, DataTable, EmptyState, ErrorState, LoadingBlock, PageHeader, SearchBar } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/useAsync";
import QuestionsPerPaper from "./QuestionsPerPaper";

/** A question, with every original wording when papers ask it differently. */
function Question({ item }) {
  const wordings = item.wordings.filter((w, i, all) => all.findIndex((o) => o.question === w.question) === i);
  if (wordings.length < 2) return <span className="font-medium">{item.question}</span>;
  return (
    <span className="block">
      <span className="font-medium">{item.question}</span>
      <details className="mt-1 text-muted">
        <summary className="py-1 text-primary">Compare {wordings.length} wordings</summary>
        <ul className="mt-1 space-y-2 text-left">{wordings.map((w) => <li key={w.question}>{w.question}<span className="block text-xs">{w.paper.filename}</span></li>)}</ul>
      </details>
    </span>
  );
}

export default function Revision() {
  const role = useOutletContext();
  const analysis = useLoad(api.analyseQuestions);
  const [query, setQuery] = useState("");
  const { data } = analysis;
  const rows = (data?.questions ?? []).map((q, id) => ({ ...q, id })).filter((q) => q.question.toLowerCase().includes(query.toLowerCase()));
  const repeated = data?.questions.filter((q) => q.paper_count > 1).length;

  let content;
  if (analysis.error) content = <ErrorState error={analysis.error} onRetry={analysis.reload} />;
  else if (!data) content = <LoadingBlock label="Analysing papers" rows={6} />;
  else if (!data.total_papers) content = <EmptyState icon={FileQuestion} title="No past papers yet" action={<Button to={`/${role}/knowledge-library`}>Add past papers</Button>}>Upload question papers and choose “Past papers” as the type.</EmptyState>;
  else
    content = (
      <>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-4">
          <p className="text-sm text-muted">{data.questions.length} questions in {data.total_papers} papers. {repeated ? `${repeated} appear in more than one paper.` : "No question appears in more than one paper ."}</p>
          <SearchBar label="Search questions" value={query} onChange={(e) => setQuery(e.target.value)} className="w-full sm:w-64" />
        </div>
        {rows.length ? <DataTable caption="Questions from your past papers" rows={rows} columns={[
          { key: "question", label: "Question", render: (q) => <Question item={q} /> },
          { key: "paper_count", label: "Papers", render: (q) => <Badge tone={q.paper_count > 1 ? "primary" : "neutral"}>{q.paper_count} of {data.total_papers}</Badge> },
          { key: "papers", label: "Found in", render: (q) => <span className="text-muted">{q.papers.map((p) => p.filename).join(", ")}</span> },
        ]} /> : <EmptyState icon={FileQuestion} title="No matching questions">Try a different word.</EmptyState>}
      </>
    );

  return (
    <>
      <PageHeader title="Smart Revision" description="Questions found in your past papers, with the most repeated first. Questions that ask the same thing in other words are counted together." />
      {data?.questions.length > 0 && <Card className="mb-6"><QuestionsPerPaper questions={data.questions} /></Card>}
      <Card>{content}</Card>
    </>
  );
}
