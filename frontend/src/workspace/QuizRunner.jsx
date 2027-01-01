import { Check, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Badge, Button, ErrorState } from "../components/ui";
import { api } from "../lib/api";
import { useAction } from "../lib/useAsync";

const LETTERS = ["A", "B", "C", "D"];

function Result({ result }) {
  const heading = useRef(null);
  useEffect(() => heading.current.focus(), []);
  return (
    <div>
      <h3 ref={heading} tabIndex={-1} className="text-xl outline-none">You got {result.correct} of {result.total} right</h3>
      <p className="mt-1 text-sm text-muted">Your score is saved and now counts in your evidence map and study plans.</p>
      <ol className="mt-5 space-y-5">
        {result.questions.map((q, i) => (
          <li key={i} className="rounded-xl border border-line p-4">
            <div className="flex items-start justify-between gap-3">
              <p className="font-medium leading-7 wrap-anywhere">{i + 1}. {q.question}</p>
              <Badge tone={q.correct ? "success" : "danger"}>{q.correct ? <Check aria-hidden className="size-3.5" /> : <X aria-hidden className="size-3.5" />}{q.correct ? "Right" : "Wrong"}</Badge>
            </div>
            {!q.correct && <p className="mt-2 text-sm text-muted">Your answer: {q.chosen === null ? "none" : q.options[q.chosen]}</p>}
            <p className="mt-1 text-sm">Correct answer: <strong>{q.options[q.answer]}</strong></p>
            <blockquote className="mt-3 rounded-lg bg-sunken p-3 text-sm leading-6">{q.explanation}<footer className="mt-1 text-muted">{q.filename ?? "A document you deleted"}, page {q.page}</footer></blockquote>
          </li>
        ))}
      </ol>
    </div>
  );
}

/** Take a quiz. The server keeps the correct answers until the quiz is submitted. */
export default function QuizRunner({ quiz, onDone }) {
  const [answers, setAnswers] = useState(() => quiz.questions.map(() => null));
  const marking = useAction(async () => {
    const result = await api.submitQuiz(quiz.id, answers);
    onDone?.();
    return result;
  });
  if (marking.data) return <Result result={marking.data} />;
  const left = answers.filter((a) => a === null).length;

  return (
    <form onSubmit={(event) => { event.preventDefault(); marking.run(); }}>
      <ol className="space-y-7">
        {quiz.questions.map((q, i) => (
          <li key={i}>
            <fieldset>
              <legend className="leading-7 font-medium wrap-anywhere">{i + 1}. {q.question}</legend>
              <p className="mt-0.5 text-sm text-muted">{q.topic_title}</p>
              <div className="mt-3 grid gap-2 sm:grid-cols-2">
                {q.options.map((option, n) => (
                  <label key={n} className={`flex min-h-11 cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 text-sm focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary ${answers[i] === n ? "border-primary bg-primary-soft font-medium" : "border-line hover:border-primary"}`}>
                    <input type="radio" name={`${quiz.id}-${i}`} checked={answers[i] === n} onChange={() => setAnswers(answers.map((a, at) => (at === i ? n : a)))} className="sr-only" />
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
