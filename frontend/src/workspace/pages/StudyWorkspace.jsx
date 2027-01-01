import { NotebookPen, Sparkles } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingBlock, PageHeader, Select, Textarea } from "../../components/ui";
import Markdown from "../../components/Markdown";
import { api } from "../../lib/api";
import { SubjectSelect, useChange } from "../forms";
import { NeedsGemini } from "../shared";
import { useWorkspace } from "../WorkspaceContext";

/** `free` means the tool also works without Gemini. */
const ACTIONS = {
  ask: { label: "Ask a question", field: "Your question", required: true, free: true },
  explanation: { label: "Explain a concept", field: "Concept", required: true },
  summary: { label: "Summarise a topic", field: "Topic" },
  concise_notes: { label: "Make short notes", field: "Topic" },
  exam_questions: { label: "Important exam questions", field: "Topic", count: true, free: true },
};
const SUPPORT = {
  supported: ["success", "Supported by your documents"],
  partly: ["warning", "Partly supported. Check the sources"],
  not_supported: ["danger", "Not found in your documents"],
  general: ["warning", "General knowledge, not from your documents"],
};
const MODE = { gemini: "Written by Gemini", search: "Matching passages, no AI", analysis: "From your past papers, no AI" };

function Reply({ reply, title, onGeneral }) {
  const change = useChange();
  const { subjects } = useWorkspace();
  const [note, setNote] = useState(null);
  const [tone, label] = SUPPORT[reply.support];
  // Without Gemini, a search reply is only an introduction. The passages are the content.
  const content = reply.mode === "search" ? reply.sources.map((s) => `${s.excerpt.replace(/^/gm, "> ")}\n>\n> ${s.filename}, page ${s.page}`).join("\n\n") : reply.text;
  const saveNote = () => change(async () => {
    const sources = reply.sources.map(({ document_id, filename, page }) => ({ document_id, filename, page }));
    setNote(await api.createNote({ title: title.slice(0, 200), content, origin: reply.mode === "gemini" ? "ai" : "manual", subject_id: reply.subject_id, source_document_id: reply.document_id, sources }));
    subjects.reload();
  }, "Saved to Notes.");
  const found = reply.support !== "not_supported";
  return (
    <div>
      <div className="mb-4 flex flex-wrap gap-2"><Badge tone={tone}>{label}</Badge><Badge tone="accent">{MODE[reply.mode]}</Badge></div>
      <Markdown>{reply.text}</Markdown>
      {reply.support === "general" && <p className="mt-4 text-sm text-muted">Gemini can be wrong. Check important points in your textbook.</p>}
      {!found && onGeneral && <Button variant="secondary" className="mt-5" onClick={onGeneral}><Sparkles aria-hidden className="size-4" />Answer from general knowledge</Button>}
      {found && (
        <div className="mt-5 flex flex-wrap gap-3">
          {note ? <Button to={`/student/notes?note=${note.id}`} variant="secondary"><NotebookPen aria-hidden className="size-4" />Open the note</Button> : <Button variant="secondary" onClick={saveNote}><NotebookPen aria-hidden className="size-4" />Save as note</Button>}
        </div>
      )}
      {reply.sources.length > 0 && (
        <section className="mt-6 border-t border-line pt-4">
          <h3 className="mb-2">Sources</h3>
          <ol className="space-y-2">{reply.sources.map((s) => <li key={s.number} className="text-sm"><details open={reply.mode === "search"}><summary className="text-primary">[{s.number}] {s.filename}, page {s.page}</summary><blockquote className="mt-2 rounded-lg bg-sunken p-3 leading-6 whitespace-pre-wrap wrap-anywhere">{s.excerpt}</blockquote></details></li>)}</ol>
        </section>
      )}
    </div>
  );
}

export default function StudyWorkspace() {
  const { status, documents } = useWorkspace();
  const [params] = useSearchParams();
  const [action, setAction] = useState("ask");
  const [document, setDocument] = useState(params.get("document") ?? "");
  const [subject, setSubject] = useState(params.get("subject") ?? "");
  const [text, setText] = useState("");
  const [count, setCount] = useState("5");
  const [state, setState] = useState({});
  const call = useRef(null);
  useEffect(() => () => call.current?.abort(), []);
  const ready = (documents.data ?? []).filter((d) => d.status === "ready" && (!subject || d.subject_id === subject));
  const tool = ACTIONS[action];
  const ai = !!status.data?.ai_configured;
  const general = !!documents.data && !ready.length; // Nothing to read, so Gemini answers by itself.
  const off = status.data?.ai_configured === false && (!tool.free || general);
  const needsText = tool.required || general;

  const run = async (job) => {
    const controller = new AbortController();
    call.current?.abort();
    call.current = controller;
    setState({ job, loading: true });
    const { action: kind, text: request, document_id, subject_id, count: amount, use_documents } = job;
    try {
      const reply = await api.generate({ action: kind, request, document_id, subject_id, count: amount, ...(use_documents === false && { use_documents }) }, controller.signal);
      if (!controller.signal.aborted) setState({ job, reply });
    } catch (error) {
      if (!controller.signal.aborted) setState({ job, error });
    }
  };
  const cancel = () => { call.current.abort(); setState({ job: state.job, cancelled: true }); };
  const submit = (event) => {
    event.preventDefault();
    run({ action, text: text.trim(), document_id: document || null, subject_id: subject || null, count: Number(count) });
  };
  const titleOf = (job) => [ACTIONS[job.action].label, job.text || documents.data?.find((d) => d.id === job.document_id)?.filename].filter(Boolean).join(": ");

  return (
    <>
      <PageHeader title="Ask AI" description="Ask about your study material, or any engineering topic when you have none. Each reply shows where it comes from." />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[320px_minmax(0,1fr)]">
        <Card as="form" onSubmit={submit} className="space-y-5">
          <Select label="What do you need?" value={action} onChange={(e) => setAction(e.target.value)} options={Object.entries(ACTIONS).map(([value, { label }]) => ({ value, label }))} />
          <SubjectSelect empty="All subjects" value={subject} onChange={(e) => { setSubject(e.target.value); setDocument(""); }} />
          <Select key={documents.data ? "ready" : "loading"} label="Document" value={document} onChange={(e) => setDocument(e.target.value)} options={[{ value: "", label: "All documents" }, ...ready.map((d) => ({ value: d.id, label: d.filename }))]} />
          {tool.field && <Textarea label={tool.field} value={text} onChange={(e) => setText(e.target.value)} rows={3} minLength={needsText ? 3 : undefined} maxLength={2000} required={needsText} hint={needsText ? undefined : "Optional. Empty covers the whole selection."} />}
          {tool.count && <Select label="Questions" value={count} onChange={(e) => setCount(e.target.value)} options={["3", "5", "10", "15"].map((v) => ({ value: v, label: `Up to ${v}` }))} />}
          {off && <NeedsGemini>{general ? "Without documents, answers need Google Gemini." : undefined}</NeedsGemini>}
          {general && ai && <p className="rounded-lg bg-sunken p-3 text-sm leading-6 text-muted">{subject ? "This subject has no documents yet" : "You have no documents yet"}, so Gemini answers from general knowledge.</p>}
          <Button type="submit" className="w-full" loading={state.loading} disabled={off}>{action === "ask" ? "Ask" : "Create"}</Button>
        </Card>
        <Card as="section" aria-label="Reply">
            {state.loading && <><LoadingBlock label={general || state.job.use_documents === false ? "Writing your answer" : "Reading your documents"} rows={5} /><Button variant="secondary" className="mt-5" onClick={cancel}>Cancel</Button></>}
            {state.error && <ErrorState error={state.error} onRetry={() => run(state.job)} />}
            {state.cancelled && <EmptyState title="Cancelled" action={<Button variant="secondary" onClick={() => run(state.job)}>Try again</Button>}>Nothing was saved.</EmptyState>}
            {state.reply && <Reply key={JSON.stringify(state.job)} reply={state.reply} title={titleOf(state.job)} onGeneral={ai && state.job.text.length >= 3 ? () => run({ ...state.job, document_id: null, use_documents: false }) : undefined} />}
            {!state.job && <EmptyState icon={Sparkles} title="What do you want to study?" action={documents.data && !documents.data.length && <Button to="/student/knowledge-library">Add documents</Button>}>{documents.data && !documents.data.length ? (ai ? "Ask any engineering question now. Add your notes to get answers with page numbers from them." : "Add documents first. Without Gemini, answers are searched in your own files.") : ai ? "Answers come from your documents, with the page numbers." : "Without Gemini, questions are answered with matching passages from your files, and exam questions come from your past papers."}</EmptyState>}
        </Card>
      </div>
    </>
  );
}
