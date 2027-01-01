import { Check, CircleAlert, CircleDot, History, LoaderCircle, MessageSquarePlus, Quote, Send, Sparkles, ThumbsDown, ThumbsUp, Workflow } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge, Button, Card, EmptyState, ErrorState, Modal, PageHeader, Select, Tabs, Textarea } from "../../components/ui";
import Markdown from "../../components/Markdown";
import { api } from "../../lib/api";
import { PLANNED_AGENTS } from "../../landing/content";
import { DocumentList, Downloads, NeedsGemini, UploadPanel } from "../shared";
import { useWorkspace } from "../WorkspaceContext";

/**
 * The API replies once, when a run has finished, so only "waiting", "processing",
 * "completed" and "failed" are used today. "retrieving" and "executing" are ready
 * for live events. Never show them without a real event from the API.
 */
const RUN_STATES = {
  waiting: { label: "Waiting for input", tone: "neutral", icon: CircleDot },
  processing: { label: "Processing", tone: "primary", icon: LoaderCircle, spin: true },
  retrieving: { label: "Retrieving knowledge", tone: "primary", icon: LoaderCircle, spin: true },
  executing: { label: "Executing tools", tone: "primary", icon: LoaderCircle, spin: true },
  completed: { label: "Completed", tone: "success", icon: Check },
  failed: { label: "Failed", tone: "danger", icon: CircleAlert },
};
export function RunState({ state }) {
  const { label, tone, icon: Icon, spin } = RUN_STATES[state];
  return <Badge tone={tone}><Icon aria-hidden className={`size-3.5 ${spin ? "animate-spin" : ""}`} />{label}</Badge>;
}

const AGENTS = [
  { value: "study", label: "Study Agent", hint: "Uses tools to search your files, analyse papers and build plans." },
  { value: "answer", label: "Answer Writer", hint: "Writes an exam answer from your documents with Gemini." },
  ...PLANNED_AGENTS.map((a) => ({ value: a.name, label: `${a.name} (planned)`, disabled: true })),
];
const EXAMPLES = ["Find repeated questions in my past papers and build a 7-day study plan", "Search my notes for K-Means"];

function ConversationList({ onPick }) {
  const { conversations, active, setActiveId, startConversation } = useWorkspace();
  return (
    <div>
      <Button variant="secondary" className="w-full" onClick={() => { startConversation(); onPick?.(); }}><MessageSquarePlus aria-hidden className="size-4" />New conversation</Button>
      <ul className="mt-3 space-y-1">
        {conversations.map((c) => (
          <li key={c.id}>
            <button type="button" aria-current={c.id === active.id || undefined} onClick={() => { setActiveId(c.id); onPick?.(); }} className={`min-h-11 w-full truncate rounded-lg px-3 text-left text-sm ${c.id === active.id ? "bg-primary-soft font-medium text-primary" : "text-muted hover:bg-sunken"}`}>{c.title}</button>
          </li>
        ))}
      </ul>
      <p className="mt-4 text-sm leading-6 text-muted">Conversations last until you refresh the page.</p>
    </div>
  );
}

function Feedback({ message, conversationId }) {
  const { setFeedback } = useWorkspace();
  return (
    <div className="flex flex-wrap items-center gap-1 text-sm text-muted">
      {[["good", "Helpful", ThumbsUp], ["bad", "Not helpful", ThumbsDown]].map(([value, label, Icon]) => (
        <Button key={value} variant="ghost" size="icon" aria-label={label} aria-pressed={message.feedback === value} onClick={() => setFeedback(conversationId, message.id, message.feedback === value ? undefined : value)} className={message.feedback === value ? "bg-primary-soft text-primary" : ""}><Icon aria-hidden className="size-4" /></Button>
      ))}
      {message.feedback && <span>Noted on this page only. It is not sent anywhere yet.</span>}
    </div>
  );
}

function Message({ message, conversationId }) {
  if (message.from === "user") return <p className="ml-auto w-fit max-w-[85%] rounded-xl rounded-br-sm bg-brand px-4 py-3 leading-7 wrap-anywhere whitespace-pre-wrap text-white">{message.text}</p>;
  return (
    <div className="space-y-4">
      <RunState state={message.state} />
      {message.error && <ErrorState error={message.error} />}
      {message.mode === "local" && <p className="text-sm text-muted">This run used fixed rules, because Gemini is not set up.</p>}
      {message.text && <Markdown>{message.text}</Markdown>}
      <Downloads files={message.downloads} />
      {message.state === "completed" && <Feedback message={message} conversationId={conversationId} />}
    </div>
  );
}

export function ActivityTimeline({ run }) {
  if (!run) return <EmptyState icon={Workflow} title="No activity yet">The tools used for a request are listed here when it finishes.</EmptyState>;
  return (
    <div>
      <div className="mb-4"><RunState state={run.state} /></div>
      {run.steps?.length ? (
        <ol>
          {run.steps.map((step, i) => (
            <li key={i} className="relative flex gap-3 pb-5 not-last:before:absolute not-last:before:top-6 not-last:before:bottom-0 not-last:before:left-3 not-last:before:w-px not-last:before:bg-line">
              <span className={`z-10 flex size-6 shrink-0 items-center justify-center rounded-full ${step.ok ? "bg-success-soft text-success" : "bg-danger-soft text-danger"}`}>{step.ok ? <Check aria-hidden className="size-3.5" /> : <CircleAlert aria-hidden className="size-3.5" />}</span>
              <div className="min-w-0 text-sm"><p className="font-semibold">{step.label}<span className="sr-only">{step.ok ? ", done" : ", failed"}</span></p><p className="mt-0.5 text-muted wrap-anywhere">{step.summary}</p><code className="mt-1 block text-xs text-muted wrap-anywhere">{step.tool}</code></div>
            </li>
          ))}
        </ol>
      ) : (
        <p className="text-sm leading-6 text-muted">{run.state === "processing" ? "Steps appear when the run finishes." : "This request did not use any tools."}</p>
      )}
    </div>
  );
}

export function SourcePanel({ run }) {
  if (!run?.sources?.length) return <EmptyState icon={Quote} title="No sources">Passages found in your documents are listed here. Page numbers come with document search in phase 2.</EmptyState>;
  const quoted = run.sources.some((s) => s.excerpt);
  return (
    <div>
      <p className="mb-3 text-sm text-muted">{quoted ? "Passages the agent found:" : "Files given to Gemini for this answer:"}</p>
      <ul className="space-y-3">{run.sources.map((s, i) => <li key={i} className="rounded-lg bg-sunken p-3 text-sm wrap-anywhere"><p className="font-semibold">{s.filename}</p>{s.excerpt && <p className="mt-1 leading-6 text-muted">{s.excerpt}</p>}</li>)}</ul>
    </div>
  );
}

export default function AiWorkspace() {
  const { active, send, status } = useWorkspace();
  const [agent, setAgent] = useState("study");
  const [marks, setMarks] = useState("5");
  const [text, setText] = useState("");
  const [history, setHistory] = useState(false);
  const log = useRef(null);
  const run = active.messages.findLast((msg) => msg.from === "assistant");
  const busy = run?.state === "processing";
  const blocked = agent === "answer" && status.data?.ai_configured === false;

  useEffect(() => {
    // Show the start of the newest exchange. Only the conversation scrolls, not the page.
    const request = log.current.children[active.messages.length - 2];
    log.current.scrollTop = request ? request.offsetTop - 20 : 0;
  }, [active.messages]);

  const submit = (event) => {
    event.preventDefault();
    const request = text.trim();
    if (request.length < 3 || busy || blocked) return;
    setText("");
    send(active.id, request, () => (agent === "study" ? api.runAgent(request) : api.writeAnswer({ question: request, marks: Number(marks) })));
  };

  return (
    <>
      <PageHeader title="AI Knowledge Workspace" description="Add your documents, choose an agent and give it a task." actions={<Button variant="secondary" className="xl:hidden" onClick={() => setHistory(true)}><History aria-hidden className="size-4" />Conversations</Button>} />
      <Modal open={history} onClose={() => setHistory(false)} title="Conversations"><ConversationList onPick={() => setHistory(false)} /></Modal>
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px] xl:grid-cols-[200px_minmax(0,1fr)_320px]">
        <aside aria-label="Conversations" className="max-xl:hidden"><ConversationList /></aside>
        <Card as="section" aria-label="Conversation" className="p-0!">
          <div ref={log} aria-live="polite" className="relative max-h-[60dvh] min-h-72 space-y-6 overflow-y-auto p-5">
            {active.messages.map((msg) => <Message key={msg.id} message={msg} conversationId={active.id} />)}
            {!active.messages.length && (
              <EmptyState icon={Sparkles} title="What would you like to do?" action={<div className="grid gap-2">{EXAMPLES.map((e) => <Button key={e} variant="secondary" className="h-auto py-2.5 text-left font-medium" onClick={() => { setAgent("study"); setText(e); }}>{e}</Button>)}</div>}>
                Choose an example or write your own request below.
              </EmptyState>
            )}
          </div>
          <form onSubmit={submit} className="space-y-4 border-t border-line p-5">
            <div className="grid gap-4 sm:grid-cols-[1fr_140px]">
              <Select label="Agent" options={AGENTS} value={agent} onChange={(e) => setAgent(e.target.value)} hint={AGENTS.find((a) => a.value === agent).hint} />
              {agent === "answer" && <Select label="Marks" options={["2", "5", "10"].map((v) => ({ value: v, label: `${v} marks` }))} value={marks} onChange={(e) => setMarks(e.target.value)} />}
            </div>
            {agent === "answer" && <NeedsGemini>The Answer Writer needs Google Gemini.</NeedsGemini>}
            <Textarea label={agent === "study" ? "Your goal" : "Exam question"} rows={3} maxLength={2000} value={text} onChange={(e) => setText(e.target.value)} />
            <div className="flex items-center justify-between gap-4"><RunState state={busy ? "processing" : "waiting"} /><Button type="submit" loading={busy} disabled={blocked || text.trim().length < 3}>{!busy && <Send aria-hidden className="size-4" />}Send</Button></div>
          </form>
        </Card>
        <Card as="aside" aria-label="Run details" className="pt-2">
          <Tabs label="Run details" tabs={[
            { id: "files", label: "Files", content: <div className="space-y-5"><UploadPanel /><DocumentList compact /></div> },
            { id: "activity", label: "Activity", content: <ActivityTimeline run={run} /> },
            { id: "sources", label: "Sources", content: <SourcePanel run={run} /> },
          ]} />
        </Card>
      </div>
    </>
  );
}
