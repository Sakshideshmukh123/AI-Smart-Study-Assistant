import { Activity } from "lucide-react";
import { useState } from "react";
import { Card, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { addDays, dayOf, formatDay, toMoment } from "../../lib/dates";
import { useSearch } from "../../lib/useAsync";
import { ACTIVITIES, ActivityList } from "../activity";
import { Pagination } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

export default function ActivityPage() {
  const { zone } = useWorkspace();
  const [filters, setFilters] = useState({ page: 1, type: "", from: "", to: "" });
  const set = (name) => (event) => setFilters({ ...filters, page: 1, [name]: event.target.value });
  const { page, type, from, to } = filters;
  const found = useSearch(api.activities, { page, page_size: 20, activity_type: type, start: from && toMoment(from, "00:00", zone), end: to && toMoment(addDays(to, 1), "00:00", zone) });
  const days = [];
  for (const item of found.data?.items ?? []) {
    const day = dayOf(item.created_at, zone);
    if (days.at(-1)?.day !== day) days.push({ day, items: [] });
    days.at(-1).items.push(item);
  }
  return (
    <>
      <PageHeader title="Activity Timeline" description="What you did, newest first." />
      <Card>
        <div className="mb-5 grid gap-4 sm:grid-cols-3">
          <Select label="Type" value={type} onChange={set("type")} options={[{ value: "", label: "All activity" }, ...Object.entries(ACTIVITIES).map(([value, { label }]) => ({ value, label }))]} />
          <Input label="From" type="date" value={from} max={to || undefined} onChange={set("from")} />
          <Input label="To" type="date" value={to} min={from || undefined} onChange={set("to")} />
        </div>
        {found.error ? <ErrorState error={found.error} onRetry={found.reload} /> : !found.data ? <LoadingBlock label="Loading activity" rows={5} /> : !days.length ? <EmptyState icon={Activity} title={type || from || to ? "No matches" : "No activity yet"}>{type || from || to ? "Try other filters." : "Uploads, quizzes, sessions, goals and tasks appear here."}</EmptyState> : (
          <>
            {days.map(({ day, items }) => <section key={day} className="mb-5 last:mb-0"><h2 className="text-base">{formatDay(day, { weekday: "long", day: "numeric", month: "long", year: "numeric" })}</h2><ActivityList items={items} zone={zone} timeOnly /></section>)}
            <Pagination data={found.data} onPage={(next) => setFilters({ ...filters, page: next })} />
          </>
        )}
      </Card>
    </>
  );
}
