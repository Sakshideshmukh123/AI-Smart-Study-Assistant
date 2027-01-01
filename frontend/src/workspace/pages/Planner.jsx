import { CheckCircle2, ChevronLeft, ChevronRight, Circle, Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, ConfirmDialog, ErrorState, Input, LoadingBlock, PageHeader, Select, Textarea } from "../../components/ui";
import { api } from "../../lib/api";
import { addDays, addMonths, dayOf, daysFrom, formatDay, formatMinutes, formatMoment, timeOf, toMoment, weekStart } from "../../lib/dates";
import { useSearch } from "../../lib/useAsync";
import { FormDialog, PRIORITY, priorityOptions, SubjectSelect, useChange, useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const VIEWS = [["day", "Day"], ["week", "Week"], ["month", "Month"], ["late", "Late"]];
const STATUS = [{ value: "", label: "Any status" }, { value: "open", label: "Open" }, { value: "completed", label: "Completed" }];

/** All tasks that match, over as many pages as needed. */
async function loadTasks(filters) {
  const items = [];
  for (let page = 1; ; page++) {
    const reply = await api.tasks({ ...filters, page, page_size: 100 });
    items.push(...reply.items);
    if (!reply.items.length || items.length >= reply.total) return items;
  }
}

/** The days a view shows. */
function rangeOf(view, day) {
  if (view === "day") return [day, 1];
  if (view === "week") return [weekStart(day), 7];
  const first = weekStart(`${day.slice(0, 7)}-01`);
  const next = addMonths(day, 1);
  return [first, addDays(first, 35) < next ? 42 : 35];
}

function TaskForm({ task, zone, onClose, onSaved }) {
  const moment = (day, time) => (day ? toMoment(day, time || "23:59", zone) : null);
  return (
    <FormDialog open onClose={onClose} title={task.id ? "Edit task" : "New task"} onSave={async (form) => {
      const data = {
        title: form.get("title"), description: form.get("description"), subject_id: form.get("subject") || null, priority: form.get("priority"),
        scheduled_at: moment(form.get("day"), form.get("time")), estimated_minutes: Number(form.get("minutes")), deadline: moment(form.get("deadline")),
      };
      await (task.id ? api.saveTask(task.id, data) : api.createTask(data));
      onSaved();
    }}>
      <Input label="Title" name="title" defaultValue={task.title} maxLength={200} required />
      <Textarea label="Description" name="description" defaultValue={task.description} rows={2} maxLength={2000} />
      <div className="grid grid-cols-2 gap-4">
        <Input label="Day" name="day" type="date" defaultValue={task.scheduled_at ? dayOf(task.scheduled_at, zone) : task.day} required />
        <Input label="Time" name="time" type="time" defaultValue={task.scheduled_at ? timeOf(task.scheduled_at, zone) : "18:00"} required />
        <Input label="Minutes" name="minutes" type="number" min={5} max={720} defaultValue={task.estimated_minutes ?? 30} required />
        <Select label="Priority" name="priority" defaultValue={task.priority ?? "medium"} options={priorityOptions} />
      </div>
      <SubjectSelect name="subject" defaultValue={task.subject_id ?? ""} current={task.subject_id} />
      <Input label="Deadline" name="deadline" type="date" defaultValue={task.deadline ? dayOf(task.deadline, zone) : ""} hint="Optional. It ends at 23:59 on that day." />
    </FormDialog>
  );
}

export default function Planner() {
  const { zone } = useWorkspace();
  const subjectName = useSubjectName();
  const change = useChange();
  const today = dayOf(Date.now(), zone);
  const [view, setView] = useState("week");
  const [chosen, setDay] = useState(null);
  const day = chosen ?? today;
  const [subject, setSubject] = useState("");
  const [status, setStatus] = useState("");
  const [form, setForm] = useState(null);
  const [removing, setRemoving] = useState(null);
  const late = view === "late";
  const [first, length] = rangeOf(late ? "day" : view, day);
  const range = late ? { status: "late" } : { start: toMoment(first, "00:00", zone), end: toMoment(addDays(first, length), "00:00", zone), status };
  const tasks = useSearch(loadTasks, { ...range, subject_id: subject }, 80);
  const apply = async (call, message) => { if (await change(call, message)) tasks.reload(); };
  const move = (step) => setDay(view === "month" ? addMonths(day, step) : addDays(day, step * (view === "week" ? 7 : 1)));
  const byDay = new Map();
  for (const t of tasks.data ?? []) {
    const key = dayOf(t.scheduled_at, zone);
    byDay.set(key, [...(byDay.get(key) ?? []), t]);
  }
  const heading = late ? "Open tasks from earlier" : view === "month" ? formatDay(day, { month: "long", year: "numeric" }) : view === "day" ? formatDay(day, { weekday: "long", day: "numeric", month: "long", year: "numeric" }) : `${formatDay(first, { day: "numeric", month: "short" })} to ${formatDay(addDays(first, 6))}`;

  const row = (t) => {
    const isLate = !t.completed_at && Date.parse(t.scheduled_at) < Date.now();
    return (
      <li key={t.id} className="rounded-lg border border-line p-2">
        <div className="flex items-start gap-1">
          <Button variant="ghost" size="icon" className="-m-1" aria-pressed={!!t.completed_at} aria-label={`${t.title} completed`} onClick={() => apply(() => api.saveTask(t.id, { is_completed: !t.completed_at }))}>{t.completed_at ? <CheckCircle2 aria-hidden className="size-5 text-success" /> : <Circle aria-hidden className="size-5" />}</Button>
          <div className="min-w-0 flex-1 py-1 text-sm">
            <p className={`font-medium wrap-anywhere ${t.completed_at ? "text-muted line-through" : ""}`}>{t.title}</p>
            <p className="text-muted">{late ? formatMoment(t.scheduled_at, zone) : formatMoment(t.scheduled_at, zone, { timeStyle: "short" })}, {formatMinutes(t.estimated_minutes)}</p>
            {t.description && view !== "week" && <p className="text-muted wrap-anywhere">{t.description}</p>}
            {t.deadline && <p className="text-muted">Due {formatMoment(t.deadline, zone, { dateStyle: "medium" })}</p>}
            <div className="mt-1 flex flex-wrap gap-1">{isLate && <Badge tone="danger">Late</Badge>}<Badge tone={PRIORITY[t.priority].tone}>{PRIORITY[t.priority].label}</Badge>{subjectName(t.subject_id) && <Badge tone="primary">{subjectName(t.subject_id)}</Badge>}</div>
          </div>
        </div>
        <div className="flex justify-end">
          {isLate && <Button variant="ghost" size="sm" aria-label={`Reschedule ${t.title} to today or tomorrow`} onClick={() => {
            const time = timeOf(t.scheduled_at, zone);
            const next = time > timeOf(Date.now(), zone) ? today : addDays(today, 1);
            const scheduled_at = toMoment(next, time, zone);
            // A task cannot be planned after its deadline, so let the student choose both.
            if (t.deadline && t.deadline < scheduled_at) setForm(t);
            else apply(() => api.saveTask(t.id, { scheduled_at }), `Moved to ${next === today ? "today" : "tomorrow"}.`);
          }}>Reschedule</Button>}
          <Button variant="ghost" size="icon" aria-label={`Edit ${t.title}`} onClick={() => setForm(t)}><Pencil aria-hidden className="size-4" /></Button>
          <Button variant="ghost" size="icon" aria-label={`Delete ${t.title}`} onClick={() => setRemoving(t)}><Trash2 aria-hidden className="size-4" /></Button>
        </div>
      </li>
    );
  };
  const empty = <p className="text-sm text-muted">Nothing planned.</p>;

  let content;
  if (tasks.error) content = <ErrorState error={tasks.error} onRetry={tasks.reload} />;
  else if (!tasks.data) content = <LoadingBlock label="Loading tasks" rows={5} />;
  else if (view === "month")
    content = (
      <ol className="grid grid-cols-7 gap-1">
        {daysFrom(first, 7).map((d) => <li key={`h${d}`} aria-hidden className="p-1 text-center text-xs font-medium text-muted">{formatDay(d, { weekday: "short" })}</li>)}
        {daysFrom(first, length).map((d) => {
          const list = byDay.get(d) ?? [];
          const open = list.filter((t) => !t.completed_at).length;
          return (
            <li key={d}>
              <button type="button" aria-label={`${formatDay(d)}, ${list.length} ${list.length === 1 ? "task" : "tasks"}, ${open} open`} onClick={() => { setDay(d); setView("day"); }} className={`flex h-full min-h-16 w-full flex-col rounded-lg border p-1.5 text-left text-sm hover:border-primary sm:min-h-24 ${d === today ? "border-primary bg-primary-soft" : "border-line"} ${d.slice(0, 7) === day.slice(0, 7) ? "" : "text-muted"}`}>
                <span className="font-medium">{Number(d.slice(8))}</span>
                <span className="w-full space-y-0.5 max-sm:hidden">{list.slice(0, 2).map((t) => <span key={t.id} className={`block truncate text-xs ${t.completed_at ? "text-muted line-through" : ""}`}>{t.title}</span>)}{list.length > 2 && <span className="block text-xs text-muted">{list.length - 2} more</span>}</span>
                {list.length > 0 && <span className="text-xs text-muted sm:hidden">{list.length}</span>}
              </button>
            </li>
          );
        })}
      </ol>
    );
  else if (view === "week")
    content = (
      <ol className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
        {daysFrom(first, 7).map((d) => <li key={d} className={`rounded-xl border p-3 ${d === today ? "border-primary" : "border-line"}`}><div className="mb-2 flex items-center justify-between"><h3 className="text-sm">{formatDay(d, { weekday: "short", day: "numeric", month: "short" })}{d === today && ", today"}</h3><Button variant="ghost" size="sm" aria-label={`Add a task on ${formatDay(d)}`} onClick={() => setForm({ day: d })}>Add</Button></div>{byDay.get(d) ? <ul className="space-y-2">{byDay.get(d).map(row)}</ul> : empty}</li>)}
      </ol>
    );
  else content = tasks.data.length ? <ul className="space-y-2">{tasks.data.map(row)}</ul> : late ? <p className="text-sm text-muted">No late tasks.</p> : empty;

  return (
    <>
      <PageHeader title="Study Planner" description={`Plan your own study tasks. Times are shown for ${zone.replaceAll("_", " ")}.`} actions={<><Button to="/student/settings" variant="secondary">Change time zone</Button><Button onClick={() => setForm({ day: late ? today : day })}>New task</Button></>} />
      <Card>
        <div className="mb-5 flex flex-wrap items-end gap-4">
          <div role="group" aria-label="View" className="flex rounded-lg border border-line p-0.5">{VIEWS.map(([id, label]) => <Button key={id} size="sm" variant={view === id ? "primary" : "ghost"} aria-pressed={view === id} onClick={() => setView(id)}>{label}</Button>)}</div>
          <div className="w-44"><SubjectSelect empty="All subjects" value={subject} onChange={(e) => setSubject(e.target.value)} /></div>
          {!late && <div className="w-36"><Select label="Status" value={status} onChange={(e) => setStatus(e.target.value)} options={STATUS} /></div>}
        </div>
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <h2 aria-live="polite" className="mr-auto text-lg">{heading}</h2>
          {!late && <div className="flex items-center gap-2"><Button variant="ghost" size="sm" onClick={() => setDay(null)}>Today</Button><Button variant="secondary" size="icon" aria-label={`Previous ${view}`} onClick={() => move(-1)}><ChevronLeft aria-hidden className="size-4" /></Button><Button variant="secondary" size="icon" aria-label={`Next ${view}`} onClick={() => move(1)}><ChevronRight aria-hidden className="size-4" /></Button></div>}
        </div>
        {content}
      </Card>
      {form && <TaskForm task={form} zone={zone} onClose={() => setForm(null)} onSaved={tasks.reload} />}
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} title="Delete this task?" confirmLabel="Delete" onConfirm={async () => { const t = removing; setRemoving(null); await apply(() => api.deleteTask(t.id), "The task was deleted."); }}>{removing?.title} will be removed from your plan.</ConfirmDialog>
    </>
  );
}
