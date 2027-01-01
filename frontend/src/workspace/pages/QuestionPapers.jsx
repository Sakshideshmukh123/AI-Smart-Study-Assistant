import { FilePenLine } from "lucide-react";
import Markdown from "../../components/Markdown";
import { Badge, Button, Card, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { useAction } from "../../lib/useAsync";
import { Downloads } from "../shared";
import { useWorkspace } from "../WorkspaceContext";

const options = (values, suffix = "") => values.map((v) => ({ value: v, label: `${v}${suffix}` }));

export default function QuestionPapers() {
  const { status } = useWorkspace();
  const paper = useAction(api.createBlueprint);
  const submit = (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    paper.run({ subject: form.get("subject").trim(), total_marks: Number(form.get("marks")), duration: form.get("duration"), use_ai: form.get("method") === "gemini" });
  };
  const { data } = paper;
  return (
    <>
      <PageHeader title="Question Paper Studio" description="Draft a paper with sections, marks and a rubric from your syllabus. Check every draft before you use it." />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[340px_minmax(0,1fr)]">
        <Card as="form" onSubmit={submit} className="space-y-5">
          <Input name="subject" label="Course or subject" maxLength={200} required />
          <Select name="marks" label="Total marks" options={options([50, 70, 100])} defaultValue={100} />
          <Select name="duration" label="Duration" options={options(["1.5 Hours", "2 Hours", "3 Hours"])} defaultValue="3 Hours" />
          <Select name="method" label="Method" defaultValue="template" hint="The template uses your syllabus topics without AI." options={[{ value: "template", label: "Template" }, { value: "gemini", label: status.data?.ai_configured ? "Gemini" : "Gemini (not set up)", disabled: !status.data?.ai_configured }]} />
          <Button type="submit" className="w-full" loading={paper.loading}>Create draft</Button>
        </Card>
        <Card aria-live="polite">
          {paper.loading && <LoadingBlock label="Creating the draft" rows={6} />}
          {paper.error && <ErrorState error={paper.error} />}
          {data && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3"><Badge tone="accent">{data.mode === "gemini" ? "Written by Gemini" : "Made from a template"}</Badge><Downloads files={data.downloads} /></div>
              {!data.topics.length && <p className="rounded-xl bg-warning-soft p-4 text-sm text-warning">No syllabus topics were found, so general topics were used. Add a syllabus to your library for a better draft.</p>}
              <Markdown>{data.text}</Markdown>
            </div>
          )}
          {!paper.loading && !paper.error && !data && <EmptyState icon={FilePenLine} title="Your draft will appear here">Add a syllabus to the library first, so that the paper covers your topics.</EmptyState>}
        </Card>
      </div>
    </>
  );
}
