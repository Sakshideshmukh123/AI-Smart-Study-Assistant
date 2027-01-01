import { Check, Minus, X } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Badge, Button, Card, ErrorState, LoadingBlock } from "../components/ui";
import { api } from "../lib/api";
import { formatSeconds } from "../lib/dates";
import { useAction, useLoad } from "../lib/useAsync";

const LETTERS = ["A", "B", "C", "D"];
const MARKS = { right: ["success", Check, "Right"], wrong: ["danger", X, "Wrong"], none: ["neutral", Minus, "Not answered"] };

/** Marked answers with explanations. */
export function QuizReview({ result, onlyMistakes = false }) {
  const shown = result.questions.map((q, position) => ({ q, position })).filter(({ q }) => !onlyMistakes || !q.correct);
  if (!shown.length) return <p className="mt-5 text-sm text-muted">No mistakes in this attempt.</p>;
  return (
    <ol className="mt-5 space-y-5">
      {shown.map(({ q, position }) => {
        const [tone, Icon, label] = MARKS[q.correct ? "right" : q.chosen === null ? "none" : "wrong"];
        return (
          <li key={position} className="rounded-xl border border-line p-4">
            <div className="flex items-start justify-between gap-3">
              <p className="font-medium leading-7 wrap-anywhere">{position + 1}. {q.question}</p>
              <Badge tone={tone}><Icon aria-hidden className="size-3.5" />{label}</Badge>
            </div>
            {!q.correct && <p className="mt-2 text-sm text-muted">Your answer: {q.chosen === null ? "none" : q.options[q.chosen]}</p>}
            <p className="mt-1 text-sm">Correct answer: <strong>{q.options[q.answer]}</strong></p>
            <blockquote className="mt-3 rounded-lg bg-sunken p-3 text-sm leading-6">{q.explanation}<footer className="mt-1 text-muted">{q.filename ?? "A document you deleted"}, page {q.page}</footer></blockquote>
          </li>
        );
      })}
    </ol>
  );
}

function Result({ result }) {
  const heading = useRef(null);
  useEffect(() => heading.current.focus(), []);
  return (
    <div>
      <h3 ref={heading} tabIndex={-1} className="text-xl outline-none">You got {result.correct} of {result.total} right</h3>
      <p className="mt-1 text-sm text-muted">{result.is_retry ? "This was a retry, so it does not change your average or your topic levels." : "Your score is saved and now counts in your progress."} Time: {formatSeconds(result.duration_seconds)}.</p>
      <QuizReview result={result} />
    </div>
  );
}

/** Starts an attempt, or continues the open one. The server keeps the correct answers until it is submitted. */
export default function QuizRunner({ quizId, onDone }) {
  const attempt = useLoad(useCallback(() => api.startAttempt(quizId), [quizId]));
  if (attempt.error) return <ErrorState error={attempt.error} onRetry={attempt.reload} />;
  if (!attempt.data) return <LoadingBlock label="Opening the quiz" rows={5} />;
  return <Questions attempt={attempt.data} onDone={onDone} />;
}

function Questions({ attempt, onDone }) {
  const [answers, setAnswers] = useState(() => attempt.questions.map(() => null));
  const marking = useAction(async () => {
    const result = await api.submitAttempt(attempt.attempt_id, answers);
    onDone?.();
    return result;
  });
  if (marking.data) return <Result result={marking.data} />;
  const left = answers.filter((a) => a === null).length;

  return (
    <form onSubmit={(event) => { event.preventDefault(); marking.run(); }}>
      <ol className="space-y-7">
        {attempt.questions.map((q, i) => (
          <li key={i}>
            <fieldset>
              <legend className="leading-7 font-medium wrap-anywhere">{i + 1}. {q.question}</legend>
              <p className="mt-0.5 text-sm text-muted">{q.topic_title}</p>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {q.options.map((option, n) => (
                  <label key={n} className={`relative flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 text-sm focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary ${answers[i] === n ? "border-primary bg-primary-soft font-medium" : "border-line hover:border-primary"}`}>
                    <input type="radio" name={`${attempt.attempt_id}-${i}`} checked={answers[i] === n} onChange={() => setAnswers(answers.map((a, at) => (at === i ? n : a)))} className="sr-only" />
                    <span aria-hidden className="text-muted">{LETTERS[n]}</span><span className="wrap-anywhere">{option}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          </li>
        ))}
      </ol>
      {marking.error && <div className="mt-5"><ErrorState error={marking.error} /></div>}
      <div className="mt-7 flex flex-wrap items-center gap-4">
        <Button type="submit" loading={marking.loading}>Check my answers</Button>
        {left > 0 && <span className="text-sm text-muted">{left} not answered. They count as wrong.</span>}
      </div>
    </form>
  );
}

/** A quiz in its own card, with its origin. */
export const QuizCard = ({ quiz, onDone }) => (
  <Card as="section" aria-label="Quiz"><Badge tone="accent" className="mb-5">{quiz.mode === "gemini" ? "Written by Gemini" : "Made from your notes"}</Badge><QuizRunner key={quiz.id} quizId={quiz.id} onDone={onDone} /></Card>
);
