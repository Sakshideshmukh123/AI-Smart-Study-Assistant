import { Check, CircleAlert, LoaderCircle, Minus, Play, Rewind, TriangleAlert, Users } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge, Button, Card, EmptyState, ErrorState, Input, PageHeader } from "../../components/ui";
import Markdown from "../../components/Markdown";
import { TEAM } from "../agents";
import { api } from "../../lib/api";
import QuizRunner from "../QuizRunner";

const nameOf = (id) => TEAM.find((a) => a.id === id)?.name ?? "Finish";
const LOOK = {
  idle: { label: "Waiting", icon: Minus, tone: "neutral" },
  working: { label: "Working", icon: LoaderCircle, tone: "primary" },
  done: { label: "Done", icon: Check, tone: "success" },
  failed: { label: "Failed", icon: CircleAlert, tone: "danger" },
  skipped: { label: "Not used", icon: Minus, tone: "neutral" },
};

/** Work out each agent's state from the events received so far, and from nothing else. */
export function agentStates(events, ended) {
  const states = Object.fromEntries(TEAM.map((a) => [a.id, { status: "idle", runs: 0 }]));
  for (const e of events) {
    if (e.type === "agent_started") states[e.agent].status = "working";
    if (e.type === "agent_finished") states[e.agent] = { status: e.status, runs: states[e.agent].runs + 1 };
    if (e.type === "decision") states.supervisor = { status: e.next === "finish" ? "done" : "working", runs: states.supervisor.runs + 1 };
  }
  if (ended) for (const s of Object.values(states)) if (s.status === "idle") s.status = "skipped";
  return states;
}

function AgentCard({ agent, state }) {
  const { label, icon: Icon, tone } = LOOK[state.status];
  return (
    <div className={`h-full rounded-xl border bg-surface p-4 transition-colors ${state.status === "working" ? "border-primary bg-primary-soft" : "border-line"}`}>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="font-display text-sm font-semibold">{agent.name}</p>
        <Badge tone={tone}><Icon aria-hidden className={`size-3.5 ${state.status === "working" ? "animate-spin" : ""}`} />{label}{state.runs > 1 && agent.id !== "supervisor" && ` ${state.runs} times`}</Badge>
      </div>
      <p className="mt-1.5 text-sm text-muted">{agent.text}</p>
    </div>
  );
}

function TeamGraph({ events, ended }) {
  const states = agentStates(events, ended);
  const [lead, ...others] = TEAM;
  return (
    <div>
      <div className="mx-auto max-w-sm"><AgentCard agent={lead} state={states[lead.id]} /></div>
      <div aria-hidden className="mx-auto h-5 w-px bg-line" />
      <ul className="grid gap-3 border-t border-line pt-5 sm:grid-cols-2 xl:grid-cols-3">{others.map((a) => <li key={a.id}><AgentCard agent={a} state={states[a.id]} /></li>)}</ul>
    </div>
  );
}

function ActivityLog({ events }) {
  const log = useRef(null);
  const shown = events.filter((e) => e.type === "decision" || e.type === "agent_finished");
  useEffect(() => { log.current.scrollTop = log.current.scrollHeight; }, [shown.length]);
  return (
    <ol ref={log} tabIndex={0} aria-label="Agent activity" className="max-h-96 space-y-1 overflow-y-auto text-sm leading-6">
      {shown.map((e, i) => e.type === "decision" ? (
        <li key={i} className="pt-2 text-muted"><span className="font-medium text-primary">Supervisor to {nameOf(e.next)}:</span> {e.reason}</li>
      ) : (
        <li key={i} className={`rounded-lg p-3 wrap-anywhere ${e.status === "failed" ? "bg-danger-soft text-danger" : "bg-sunken"}`}><span className="font-semibold">{nameOf(e.agent)}</span> <span className="text-xs text-muted">{e.ms < 1 ? "under 1" : e.ms} ms</span><p>{e.summary}</p></li>
      ))}
    </ol>
  );
}

function Plan({ result }) {
  return (
    <Card>
      <h2 className="text-lg">Your plan</h2>
      <p className="mt-1 mb-5 text-sm text-muted">Shared by evidence: how often papers ask a topic, and how much practice you still need.</p>
      {result.warnings.map((w) => <p key={w} className="mb-5 flex gap-3 rounded-xl bg-warning-soft p-4 text-sm leading-6 text-warning"><TriangleAlert aria-hidden className="mt-0.5 size-5 shrink-0" /><span>{w.replace(/[….]+$/, "")}. Add more days or hours to fit everything in.</span></p>)}
      <ol className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        {result.plan.map(({ day, sessions }) => (
          <li key={day} className="rounded-xl border border-line p-4">
            <h3 className="mb-3 text-base">Day {day}</h3>
            <ul className="space-y-3 text-sm">{sessions.map((s) => <li key={s.topic}><div className="flex justify-between gap-3"><span className="font-medium wrap-anywhere">{s.title}</span><span className="shrink-0 text-muted">{s.minutes} min</span></div><p>{s.activity}</p><p className="text-muted">Why: {s.why}</p></li>)}</ul>
          </li>
        ))}
      </ol>
    </Card>
  );
}

export default function Coach() {
  const [days, setDays] = useState("5");
  const [hours, setHours] = useState("1");
  const [events, setEvents] = useState([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState(null);
  const [replayAt, setReplayAt] = useState(null); // How many events the replay has shown, or null.
  const stop = useRef(null);
  useEffect(() => () => stop.current?.abort(), []);

  useEffect(() => {
    if (replayAt === null) return undefined;
    const timer = setTimeout(() => setReplayAt(replayAt >= events.length ? null : replayAt + 1), 700);
    return () => clearTimeout(timer);
  }, [replayAt, events.length]);

  const start = async (event) => {
    event.preventDefault();
    stop.current = new AbortController();
    setEvents([]);
    setError(null);
    setReplayAt(null);
    setRunning(true);
    try {
      await api.runCoach({ days: Number(days), hours: Number(hours) }, (e) => (e.type === "error" ? setError(new Error(e.message)) : setEvents((all) => [...all, e])), stop.current.signal);
    } catch (problem) {
      if (problem.name !== "AbortError") setError(problem);
    }
    setRunning(false);
  };

  const result = events.find((e) => e.type === "result");
  const visible = replayAt === null ? events : events.slice(0, replayAt);
  return (
    <>
      <PageHeader title="Exam Coach" description="A team of agents reads your documents, finds your gaps, builds a plan and checks it. You can follow every step." />
      <Card as="form" onSubmit={start} className="mb-6 grid items-end gap-4 sm:grid-cols-[160px_180px_auto_auto] sm:justify-start">
        <Input label="Days until the exam" type="number" min={1} max={60} required value={days} onChange={(e) => setDays(e.target.value)} />
        <Input label="Study hours per day" type="number" min={1} max={10} required value={hours} onChange={(e) => setHours(e.target.value)} />
        <Button type="submit" loading={running}>{!running && <Play aria-hidden className="size-4" />}Start the team</Button>
        {result && !running && <Button variant="secondary" disabled={replayAt !== null} onClick={() => setReplayAt(0)}><Rewind aria-hidden className="size-4" />{replayAt === null ? "Replay slowly" : "Replaying"}</Button>}
      </Card>
      {error && <div className="mb-6"><ErrorState error={error} /></div>}
      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1.5fr)_minmax(0,1fr)]">
        <Card as="section" aria-label="Agent team"><h2 className="mb-5 text-lg">Agent team</h2><TeamGraph events={visible} ended={!running && replayAt === null && (!!result || !!error)} /></Card>
        <Card as="section" aria-label="Activity">
          <h2 className="mb-2 text-lg">What happened</h2>
          {replayAt !== null && <p className="text-sm text-muted">Replay of the real run, slowed down so you can read it.</p>}
          {visible.length ? <ActivityLog events={visible} /> : <EmptyState icon={Users} title="The team is ready">Steps appear here while the agents work.</EmptyState>}
        </Card>
      </div>
      <p role="status" className="sr-only">{running ? "The agents are working" : result ? "The agents have finished" : ""}</p>
      {result && (
        <div className="mt-6 grid grid-cols-1 gap-6">
          {result.plan.length ? <Plan result={result} /> : <Card><EmptyState icon={Users} title="There is nothing to plan yet" action={<Button to="/student/knowledge-library">Add documents</Button>}>Add a syllabus first. Past papers and notes make the plan better.</EmptyState></Card>}
          {result.lesson && <Card><div className="mb-3 flex items-center justify-between gap-3"><h2 className="text-lg">Lesson: {result.lesson.title}</h2><Badge tone="accent">Written by Gemini</Badge></div><Markdown>{result.lesson.text}</Markdown></Card>}
          {result.quiz && <Card><h2 className="mb-5 text-lg">Practice quiz</h2><QuizRunner key={result.quiz.id} quizId={result.quiz.id} /></Card>}
        </div>
      )}
    </>
  );
}
