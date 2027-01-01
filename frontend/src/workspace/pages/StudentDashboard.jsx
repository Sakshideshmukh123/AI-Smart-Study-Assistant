import { ArrowRight, BookMarked, CheckCircle2, Circle, ClipboardCheck, FileText, TrendingUp } from "lucide-react";
import { useEffect, useRef } from "react";
import { Link } from "react-router";
import { Badge, Button, Card, ErrorState, PageHeader, Progress, Skeleton } from "../../components/ui";
import { isPreview, useAuth } from "../../context/AuthContext";
import { api } from "../../lib/api";
import { dayOf, formatDay, formatMoment, timeOf } from "../../lib/dates";
import { useLoad } from "../../lib/useAsync";
import { QUIZ_LEVELS } from "../evidence";
import Recommendations from "../Recommendations";
import { RewardsCard } from "../Rewards";
import { useWorkspace } from "../WorkspaceContext";

const STEPS = {
  subject: ["Add your subjects", "/student/subjects"],
  document: ["Upload notes or past papers", "/student/knowledge-library"],
  assessment: ["Take a quiz", "/student/assessments"],
};
const greeting = (hour) => (hour < 12 ? "Good morning" : hour < 18 ? "Good afternoon" : "Good evening");

function Panel({ title, to, children, empty }) {
  return (
    <Card as="section" aria-label={title}>
      <div className="mb-3 flex items-center justify-between gap-3"><h2 className="text-lg">{title}</h2><Link to={to} aria-label={`View all: ${title}`} className="inline-flex min-h-9 items-center gap-1 text-sm font-medium text-primary hover:underline">View all<ArrowRight aria-hidden className="size-4" /></Link></div>
      {empty ? <p className="text-sm text-muted">{empty}</p> : children}
    </Card>
  );
}

const Loading = () => (
  <div role="status"><span className="sr-only">Loading your dashboard</span><div className="grid grid-cols-2 gap-4 lg:grid-cols-4">{Array.from({ length: 4 }, (_, i) => <Skeleton key={i} className="h-24 w-full" />)}</div><div className="mt-6 grid gap-6 lg:grid-cols-2"><Skeleton className="h-64 w-full" /><Skeleton className="h-64 w-full" /></div></div>
);

export default function StudentDashboard() {
  const { user } = useAuth();
  const { zone, preferences } = useWorkspace();
  const { data, error, reload } = useLoad(api.dashboard);
  // Dates depend on the time zone. Load again if the first visit has just saved it.
  const loaded = data?.timezone;
  const asked = useRef(null);
  useEffect(() => {
    if (preferences.data && loaded && loaded !== zone && asked.current !== zone) { asked.current = zone; reload(); }
  }, [preferences.data, loaded, zone, reload]);

  const now = Date.now();
  const first = isPreview(user) ? "" : user.full_name.trim().split(/\s+/)[0];
  const profile = [user.course, user.study_year, user.institution].filter(Boolean).join(", ");
  const header = <PageHeader title={`${greeting(Number(timeOf(now, zone).slice(0, 2)))}${first ? `, ${first}` : ""}`} description={<>{formatDay(dayOf(now, zone), { weekday: "long", day: "numeric", month: "long", year: "numeric" })}{profile && <span className="block text-sm">{profile}</span>}{!profile && !isPreview(user) && <Link to="/student/settings" className="block text-sm text-primary underline">Add your course and college</Link>}</>} actions={<Button to="/student/assessments">Take a quiz</Button>} />;
  if (error) return <>{header}<ErrorState error={error} onRetry={reload} /></>;
  if (!data) return <>{header}<Loading /></>;

  const { stats, onboarding } = data;
  const tiles = [
    ["Subjects", data.subjects.length, BookMarked, "subjects"],
    ["Documents", stats.documents, FileText, "knowledge-library"],
    ["Quizzes done", stats.assessments_completed, ClipboardCheck, "assessment-history"],
    ["Average score", stats.average_score === null ? "No results" : `${stats.average_score}%`, TrendingUp, "analytics"],
  ];
  const left = onboarding.filter((s) => !s.done);

  return (
    <>
      {header}
      {left.length > 0 && (
        <Card as="section" aria-label="Get started" className="mb-6">
          <h2 className="text-lg">Get started</h2>
          <p className="mt-1 text-sm text-muted">{onboarding.length - left.length} of {onboarding.length} steps done.</p>
          <ol className="mt-4 grid gap-2 sm:grid-cols-3">{onboarding.map(({ key, done }) => <li key={key}><Link to={STEPS[key][1]} className={`flex min-h-11 items-center gap-2 rounded-lg border border-line px-3 py-2 text-sm hover:border-primary ${done ? "text-muted" : "font-medium"}`}>{done ? <CheckCircle2 aria-label="Done" className="size-4 shrink-0 text-success" /> : <Circle aria-hidden className="size-4 shrink-0 text-muted" />}{STEPS[key][0]}</Link></li>)}</ol>
        </Card>
      )}
      <ul className="grid grid-cols-2 gap-3 sm:gap-4 lg:grid-cols-4">
        {tiles.map(([label, value, Icon, path]) => <li key={label}><Link to={`/student/${path}`} className="block h-full rounded-xl border border-line bg-surface p-4 shadow-xs transition-colors hover:border-primary"><span className="flex items-center gap-2 text-sm text-muted"><Icon aria-hidden className="size-4 shrink-0 text-primary" />{label}</span><span className="mt-2 block font-display text-xl font-semibold sm:text-2xl">{value}</span></Link></li>)}
      </ul>
      <div className="mt-6"><RewardsCard /></div>
      <div className="mt-6"><Recommendations /></div>
      <div className="mt-6 grid grid-cols-1 items-start gap-6 lg:grid-cols-2">
        <Panel title="Your subjects" to="/student/subjects" empty={!data.subjects.length && "Add the subjects of this semester to begin."}>
          <ul className="space-y-4">{data.subjects.slice(0, 6).map((s) => <li key={s.id}><Link to={`/student/subjects?subject=${s.id}`} className="mb-1 flex justify-between gap-2 text-sm font-medium hover:text-primary"><span className="wrap-anywhere">{s.name}</span><Badge tone={QUIZ_LEVELS[s.accuracy.level].tone}>{QUIZ_LEVELS[s.accuracy.level].label}</Badge></Link><Progress label={`${s.completed_topics} of ${s.total_topics} topics completed`} value={s.total_topics ? Math.round((s.completed_topics / s.total_topics) * 100) : 0} /></li>)}</ul>
        </Panel>
        <Panel title="Recent results" to="/student/assessment-history" empty={!data.attempts.length && "Your quiz results appear here."}>
          <ul className="divide-y divide-line">{data.attempts.map((a) => <li key={a.id}><Link to={`/student/assessment-history?attempt=${a.id}`} className="flex items-center justify-between gap-3 py-2.5 text-sm hover:text-primary"><span className="min-w-0"><span className="block font-medium wrap-anywhere">{a.title}</span><span className="text-muted">{formatMoment(a.submitted_at, zone, { dateStyle: "medium" })}{a.is_retry && ", retry"}</span></span><span className="shrink-0 font-semibold">{a.percent}%</span></Link></li>)}</ul>
        </Panel>
      </div>
    </>
  );
}
