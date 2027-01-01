import { Award, Check, Flame, Lock } from "lucide-react";
import { Link } from "react-router";
import { Badge, Button, Card, ErrorState, LoadingBlock, PageHeader, Progress } from "../components/ui";
import { formatDay } from "../lib/dates";
import { useWorkspace } from "./WorkspaceContext";

const days = (n) => `${n} ${n === 1 ? "day" : "days"}`;

function Week({ week }) {
  return (
    <ul aria-label="Last 7 days" className="flex gap-2">
      {week.map((d) => <li key={d.date} className="text-center text-xs text-muted"><span className={`mb-1 flex size-8 items-center justify-center rounded-full ${d.active ? "bg-success-soft text-success" : "border border-dashed border-line"}`}>{d.active && <Check aria-hidden className="size-4" />}<span className="sr-only">{d.active ? "Studied" : "No study"}</span></span>{formatDay(d.date, { weekday: "narrow" })}</li>)}
    </ul>
  );
}

const goalText = (r) => `${Math.min(r.today_points, r.daily_goal)} of ${r.daily_goal} points today`;
const Goal = ({ r }) => <Progress label={goalText(r)} value={Math.min(100, Math.round((r.today_points / r.daily_goal) * 100))} />;

/** The small card on the dashboard. */
export function RewardsCard() {
  const { rewards } = useWorkspace();
  const r = rewards.data;
  if (rewards.error) return <ErrorState error={rewards.error} onRetry={rewards.reload} />;
  if (!r) return <Card><LoadingBlock label="Loading your streak" rows={2} /></Card>;
  const next = r.badges.filter((b) => !b.earned).sort((a, b) => b.progress / b.target - a.progress / a.target)[0];
  return (
    <Card as="section" aria-label="Daily streak">
      <div className="flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
        <div className="flex items-center gap-3"><Flame aria-hidden className={`size-9 ${r.streak_days ? "text-warning" : "text-muted"}`} /><div><h2 className="text-lg">{r.streak_days ? `${r.streak_days}-day streak` : "Start a streak today"}</h2><p className="text-sm text-muted">{r.active_today ? "You studied today. Come back tomorrow." : "Finish a quiz, lecture, topic or placement round to count today."}</p></div></div>
        <Week week={r.week} />
        <div className="min-w-48 flex-1"><Goal r={r} /></div>
        <div className="text-sm"><p className="font-semibold">Level {r.level} · {r.points} points</p>{next && <p className="text-muted">Next badge: {next.title}</p>}<Link to="/student/rewards" className="inline-flex min-h-9 items-center font-medium text-primary hover:underline">See rewards</Link></div>
      </div>
    </Card>
  );
}

/** The streak in the page header. */
export function StreakChip() {
  const { rewards } = useWorkspace();
  const n = rewards.data?.streak_days;
  if (n === undefined) return null;
  return <Link to="/student/rewards" aria-label={`Streak: ${days(n)}`} className="flex min-h-11 items-center gap-1 rounded-lg px-2 text-sm font-semibold hover:bg-sunken"><Flame aria-hidden className={`size-5 ${n ? "text-warning" : "text-muted"}`} />{n}</Link>;
}

const WAYS = [["Placement round", 40], ["Quiz", 20], ["Lecture watched", 10], ["Topic completed", 10], ["Note or document", 5]];

export default function RewardsPage() {
  const { rewards } = useWorkspace();
  const r = rewards.data;
  const header = <PageHeader title="Streaks and Rewards" description="Counted from what you really did in this app." actions={<Button to="/student/assessments">Take a quiz</Button>} />;
  if (rewards.error) return <>{header}<ErrorState error={rewards.error} onRetry={rewards.reload} /></>;
  if (!r) return <>{header}<LoadingBlock label="Loading your rewards" rows={5} /></>;
  return (
    <>
      {header}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card><h2 className="text-lg">Streak</h2><p className="mt-2 font-display text-3xl font-semibold">{days(r.streak_days)}</p><p className="mt-1 mb-4 text-sm text-muted">Longest: {days(r.longest_streak)}</p><Week week={r.week} /></Card>
        <Card><h2 className="text-lg">Level {r.level}</h2><p className="mt-2 mb-4 font-display text-3xl font-semibold">{r.points} points</p><Progress label={`${r.level_points} of ${r.level_target} to level ${r.level + 1}`} value={Math.round((r.level_points / r.level_target) * 100)} /><div className="mt-4"><Goal r={r} /></div></Card>
        <Card><h2 className="mb-2 text-lg">How to earn points</h2><dl className="divide-y divide-line text-sm">{WAYS.map(([name, n]) => <div key={name} className="flex justify-between py-2"><dt>{name}</dt><dd className="font-semibold">{n}</dd></div>)}</dl><p className="mt-2 text-sm text-muted">Up to 5 of each kind count per day. Notes and documents do not keep a streak.</p></Card>
      </div>
      <h2 className="mt-8 mb-4 text-xl">Badges</h2>
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {r.badges.map((b) => <Card as="li" key={b.key} className={b.earned ? "" : "bg-transparent!"}><div className="flex items-start justify-between">{b.earned ? <Award aria-hidden className="size-7 text-warning" /> : <Lock aria-hidden className="size-6 text-muted" />}{b.earned && <Badge tone="success">Earned</Badge>}</div><h3 className="mt-3 text-base">{b.title}</h3><p className="mt-1 mb-3 text-sm text-muted">{b.text}</p>{!b.earned && <Progress label={`${b.progress} of ${b.target}`} value={Math.round((b.progress / b.target) * 100)} />}</Card>)}
      </ul>
    </>
  );
}
