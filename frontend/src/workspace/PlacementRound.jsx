import { Check, Clock, Mic, MicOff, Minus, Volume2, VolumeX, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Badge, Button, Card, ConfirmDialog, ErrorState, LoadingBlock, PageHeader, Progress, Select, Textarea } from "../components/ui";
import { api } from "../lib/api";
import { formatSeconds } from "../lib/dates";
import { useAction, useLoad } from "../lib/useAsync";
import { KINDS, scoreTone } from "./placement";
import { canListen, canSpeak, speak, useDictation } from "./useSpeech";

const LETTERS = ["A", "B", "C", "D"];
const clock = (s) => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;

// --- Timed tests ---

/** Answers are kept in this browser until the test is submitted, so a refresh loses nothing. */
function Test({ round, onDone }) {
  const key = `examprep-test-${round.id}`;
  const [answers, setAnswers] = useState(() => {
    try { const saved = JSON.parse(localStorage.getItem(key)); if (saved?.length === round.questions.length) return saved; } catch { /* Start empty. */ }
    return round.questions.map(() => null);
  });
  const [end] = useState(() => Date.now() + round.seconds_left * 1000);
  const [left, setLeft] = useState(round.seconds_left);
  const [asking, setAsking] = useState(false);
  const submit = useAction(async () => { const done = await api.submitRound(round.id, answers); localStorage.removeItem(key); onDone(done); });
  const latest = useRef(submit.run);
  useEffect(() => { latest.current = submit.run; });
  useEffect(() => { localStorage.setItem(key, JSON.stringify(answers)); }, [key, answers]);
  useEffect(() => {
    const timer = setInterval(() => {
      const seconds = Math.max(0, Math.round((end - Date.now()) / 1000));
      setLeft(seconds);
      if (!seconds) { clearInterval(timer); latest.current(); }
    }, 1000);
    return () => clearInterval(timer);
  }, [end]);
  const open = answers.filter((a) => a === null).length;

  return (
    <Card as="form" onSubmit={(event) => { event.preventDefault(); if (open) setAsking(true); else submit.run(); }}>
      <div className="sticky top-16 z-[5] -mx-5 -mt-5 mb-6 flex items-center justify-between gap-3 rounded-t-xl border-b border-line bg-surface px-5 py-3 text-sm"><span>{answers.length - open} of {answers.length} answered</span><span role="timer" aria-label="Time left" className={`flex items-center gap-2 font-semibold ${left < 60 ? "text-danger" : ""}`}><Clock aria-hidden className="size-4" />{clock(left)}</span></div>
      <ol className="space-y-7">
        {round.questions.map((q, i) => (
          <li key={i}>
            <fieldset>
              <legend className="leading-7 font-medium whitespace-pre-line wrap-anywhere">{i + 1}. {q.question}</legend>
              <p className="mt-0.5 text-sm text-muted">{q.section}</p>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {q.options.map((option, n) => <label key={n} className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 text-sm focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary ${answers[i] === n ? "border-primary bg-primary-soft font-medium" : "border-line hover:border-primary"}`}><input type="radio" name={`q${i}`} checked={answers[i] === n} onChange={() => setAnswers(answers.map((a, at) => (at === i ? n : a)))} className="sr-only" /><span aria-hidden className="text-muted">{LETTERS[n]}</span><span className="wrap-anywhere">{option}</span></label>)}
              </div>
            </fieldset>
          </li>
        ))}
      </ol>
      {submit.error && <div className="mt-5"><ErrorState error={submit.error} onRetry={submit.run} /></div>}
      <Button type="submit" className="mt-7" loading={submit.loading}>Submit the test</Button>
      <ConfirmDialog open={asking} onClose={() => setAsking(false)} onConfirm={() => { setAsking(false); submit.run(); }} title="Submit now?" confirmLabel="Submit">{open} {open === 1 ? "question is" : "questions are"} not answered. They count as wrong.</ConfirmDialog>
    </Card>
  );
}

// --- Interviews and discussions ---

const Bubble = ({ turn }) => {
  const you = turn.speaker === "You";
  return <li className={`max-w-[88%] rounded-xl px-4 py-3 text-sm leading-6 ${you ? "ml-auto bg-brand text-white" : "bg-sunken"}`}><span className={`block text-xs font-semibold ${you ? "text-indigo-100" : "text-muted"}`}>{turn.speaker}</span><span className="whitespace-pre-line wrap-anywhere">{turn.text}</span></li>;
};

function Interview({ round, onChange, onDone }) {
  const [text, setText] = useState("");
  const [aloud, setAloud] = useState(false);
  const dictation = useDictation((sentence) => setText((old) => `${old}${old && !old.endsWith(" ") ? " " : ""}${sentence}`));
  const send = useAction(async () => {
    dictation.stop();
    const next = await api.answerRound(round.id, text.trim());
    setText("");
    onChange(next);
  });
  const finish = useAction(async () => { dictation.stop(); onDone(await api.finishRound(round.id)); });
  const { turns } = round;
  const newest = turns.slice(turns.findLastIndex((t) => t.speaker === "You") + 1).map((t) => t.text).join(" ");
  const end = useRef(null);
  useEffect(() => { end.current?.scrollIntoView?.({ block: "nearest" }); }, [turns.length]);
  useEffect(() => { if (aloud && newest) speak(newest); }, [aloud, newest]);
  const given = turns.some((t) => t.speaker === "You");

  return (
    <Card>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <Badge tone="accent">{round.answers_left ? `${round.answers_left} ${round.answers_left === 1 ? "answer" : "answers"} left` : "All answers given"}</Badge>
        {canSpeak && <Button variant="ghost" size="sm" aria-pressed={aloud} onClick={() => { if (aloud) window.speechSynthesis.cancel(); setAloud(!aloud); }}>{aloud ? <Volume2 aria-hidden className="size-4" /> : <VolumeX aria-hidden className="size-4" />}{aloud ? "Reading aloud" : "Read aloud"}</Button>}
      </div>
      <ol aria-label="Conversation" aria-live="polite" className="space-y-3">{turns.map((t, i) => <Bubble key={i} turn={t} />)}<li ref={end} aria-hidden /></ol>
      {round.answers_left > 0 ? (
        <form className="mt-6" onSubmit={(event) => { event.preventDefault(); send.run(); }}>
          <Textarea label={round.kind === "gd" ? "Your point" : "Your answer"} value={text} onChange={(e) => setText(e.target.value)} rows={5} maxLength={4000} required hint="Answer as you would speak in a real round. One or two minutes is a good length." />
          {dictation.error && <p role="alert" className="mt-2 text-sm text-danger">{dictation.error}</p>}
          {send.error && <div className="mt-4"><ErrorState error={send.error} /></div>}
          <div className="mt-4 flex flex-wrap gap-3">
            <Button type="submit" loading={send.loading} disabled={!text.trim() || finish.loading}>Send</Button>
            {canListen && <Button variant="secondary" aria-pressed={dictation.listening} onClick={dictation.listening ? dictation.stop : dictation.start}>{dictation.listening ? <MicOff aria-hidden className="size-4" /> : <Mic aria-hidden className="size-4" />}{dictation.listening ? "Stop" : "Speak"}</Button>}
            {given && <Button variant="ghost" loading={finish.loading} disabled={send.loading} onClick={finish.run}>Finish early</Button>}
          </div>
        </form>
      ) : <Button className="mt-6" loading={finish.loading} onClick={finish.run}>See my analysis</Button>}
      {finish.error && <div className="mt-4"><ErrorState error={finish.error} onRetry={finish.run} /></div>}
    </Card>
  );
}

// --- Report ---

function TestReview({ questions }) {
  const [view, setView] = useState("mistakes");
  const shown = questions.map((q, i) => ({ ...q, number: i + 1 })).filter((q) => view === "all" || !q.correct);
  return (
    <Card>
      <div className="mb-5 flex flex-wrap items-end justify-between gap-4"><h2 className="text-lg">Review the questions</h2><div className="w-44"><Select label="Show" value={view} onChange={(e) => setView(e.target.value)} options={[{ value: "mistakes", label: "Only mistakes" }, { value: "all", label: "All questions" }]} /></div></div>
      {shown.length ? <ol className="space-y-4">{shown.map((q) => <li key={q.number} className="rounded-xl border border-line p-4 text-sm"><div className="flex items-start justify-between gap-3"><p className="font-medium leading-6 whitespace-pre-line wrap-anywhere">{q.number}. {q.question}</p><Badge tone={q.correct ? "success" : q.chosen === null ? "neutral" : "danger"}>{q.correct ? <Check aria-hidden className="size-3.5" /> : q.chosen === null ? <Minus aria-hidden className="size-3.5" /> : <X aria-hidden className="size-3.5" />}{q.correct ? "Right" : q.chosen === null ? "Not answered" : "Wrong"}</Badge></div>{!q.correct && q.chosen !== null && <p className="mt-2 text-muted">Your answer: {q.options[q.chosen]}</p>}<p className="mt-1">Correct answer: <strong>{q.options[q.answer]}</strong></p><p className="mt-2 rounded-lg bg-sunken p-3 leading-6">{q.explanation}</p></li>)}</ol> : <p className="text-sm text-muted">No mistakes in this test.</p>}
    </Card>
  );
}

function AnswerReview({ turns, notes }) {
  const spoken = turns.map((t, i) => ({ ...t, before: turns.slice(0, i).findLast((b) => b.speaker !== "You") })).filter((t) => t.speaker === "You");
  return (
    <Card>
      <h2 className="mb-5 text-lg">Each answer</h2>
      <ol className="space-y-4">{spoken.map((t, i) => <li key={i} className="rounded-xl border border-line p-4 text-sm leading-6">{t.before && <p className="font-medium wrap-anywhere">{t.before.speaker === "Interviewer" ? "" : `${t.before.speaker}: `}{t.before.text}</p>}<p className="mt-2 text-muted whitespace-pre-line wrap-anywhere">You: {t.text}</p>{notes[i] && <><p className="mt-3"><Badge tone={scoreTone(notes[i].score * 10)}>{notes[i].score} of 10</Badge> <span className="wrap-anywhere">{notes[i].feedback}</span></p>{notes[i].better && <details className="mt-2"><summary className="min-h-9 text-primary">See a better answer</summary><p className="mt-1 rounded-lg bg-sunken p-3 wrap-anywhere">{notes[i].better}</p></details>}</>}</li>)}</ol>
    </Card>
  );
}

function Report({ round }) {
  const r = round.report;
  useEffect(() => { window.scrollTo(0, 0); }, []);
  const talk = !!KINDS[round.kind].ai;
  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-2">
        <Card>
          <p className="text-sm text-muted">Score</p><p className="font-display text-4xl font-semibold">{round.score}%</p>
          <p className="mt-1 mb-5 text-sm text-muted">{talk ? "Scored by Gemini from your text only. Use it as practice feedback, not as a hiring result." : `${r.correct} of ${r.total} right in ${formatSeconds(r.seconds)}${r.over_time ? ", after the time limit" : ""}.`}</p>
          <div className="space-y-4">{r.areas.map((a) => <Progress key={a.name} label={a.name} value={a.score} />)}</div>
        </Card>
        <Card>
          {r.summary && <p className="mb-5 leading-7">{r.summary}</p>}
          <h2 className="text-lg">What went well</h2>
          {r.strengths.length ? <ul className="mt-2 mb-5 list-disc space-y-1 pl-5 text-sm leading-6">{r.strengths.map((s, i) => <li key={i}>{s}</li>)}</ul> : <p className="mt-2 mb-5 text-sm text-muted">No area is strong yet. Keep practising.</p>}
          <h2 className="text-lg">What to improve</h2>
          {r.improvements.length ? <ul className="mt-2 space-y-3 text-sm leading-6">{r.improvements.map((m, i) => <li key={i}><strong>{m.area}:</strong> {m.advice}{m.practice && <span className="block text-muted">Practice: {m.practice}</span>}</li>)}</ul> : <p className="mt-2 text-sm text-muted">Nothing stands out.</p>}
        </Card>
      </div>
      {talk ? <AnswerReview turns={round.turns} notes={r.answers} /> : <TestReview questions={r.questions} />}
    </div>
  );
}

export default function PlacementRound({ id, onBack, onChange }) {
  const loaded = useLoad(useCallback(() => api.placementRound(id), [id]));
  const [changed, setChanged] = useState(null);
  const round = changed ?? loaded.data;
  const done = (next) => { setChanged(next); onChange(); };
  return (
    <>
      <PageHeader title={round?.title ?? "Placement round"} description={round && [round.role, round.status === "completed" ? "Your analysis" : null].filter(Boolean).join(" · ")} actions={<Button variant="secondary" onClick={onBack}>Back to placement</Button>} />
      {loaded.error ? <ErrorState error={loaded.error} onRetry={loaded.reload} /> : !round ? <LoadingBlock label="Opening the round" rows={6} /> : round.report ? <Report round={round} /> : KINDS[round.kind].ai ? <Interview round={round} onChange={setChanged} onDone={done} /> : <Test key={round.id} round={round} onDone={done} />}
    </>
  );
}
