import { CalendarDays } from "lucide-react";
import Markdown from "../../components/Markdown";
import { Button, Card, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, Textarea } from "../../components/ui";
import { api } from "../../lib/api";
import { useAction } from "../../lib/useAsync";
import { Downloads, NeedsGemini } from "../shared";
import { useWorkspace } from "../WorkspaceContext";

/** A local date as YYYY-MM-DD. toISOString would give the UTC date. */
const dayFromNow = (days) => {
  const d = new Date();
  d.setDate(d.getDate() + days);
  return [d.getFullYear(), String(d.getMonth() + 1).padStart(2, "0"), String(d.getDate()).padStart(2, "0")].join("-");
};

export default function StudyPlan() {
  const { status } = useWorkspace();
  const plan = useAction(api.createStudyPlan);
  const submit = (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    plan.run({
      exam_date: form.get("date"),
      daily_hours: Number(form.get("hours")),
      subjects: form.get("subjects").split("\n").map((s) => s.trim()).filter(Boolean),
    });
  };
  return (
    <>
      <PageHeader title="Learning Roadmap" description="Build a day-by-day plan up to your exam. Questions from your past papers are included." />
      <NeedsGemini>Study plans need Google Gemini. The Study Agent can build a simpler timetable without it.</NeedsGemini>
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[340px_minmax(0,1fr)]">
        <Card as="form" onSubmit={submit} className="space-y-5">
          <Input name="date" type="date" label="Exam date" min={dayFromNow(1)} max={dayFromNow(365)} defaultValue={dayFromNow(14)} required />
          <Input name="hours" type="number" label="Study hours per day" min={1} max={10} defaultValue={3} required />
          <Textarea name="subjects" label="Topics" hint="One per line, up to 20." rows={6} required />
          <Button type="submit" className="w-full" loading={plan.loading} disabled={status.data?.ai_configured === false}>Build my plan</Button>
        </Card>
        <Card aria-live="polite">
          {plan.loading && <LoadingBlock label="Building your plan" rows={5} />}
          {plan.error && <ErrorState error={plan.error} />}
          {plan.data && <div className="space-y-5"><Downloads files={plan.data.downloads} /><Markdown>{plan.data.text}</Markdown></div>}
          {!plan.loading && !plan.error && !plan.data && <EmptyState icon={CalendarDays} title="Your plan will appear here">Enter your exam date and topics to begin.</EmptyState>}
        </Card>
      </div>
    </>
  );
}
