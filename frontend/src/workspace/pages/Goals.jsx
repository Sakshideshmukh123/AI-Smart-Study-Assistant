import { CheckCircle2, Pencil, Plus, Target, Trash2 } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, ConfirmDialog, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, Progress, Select, Textarea } from "../../components/ui";
import { api } from "../../lib/api";
import { dayOf, formatDay } from "../../lib/dates";
import { useSearch } from "../../lib/useAsync";
import { FormDialog, Pagination, PRIORITY, priorityOptions, SubjectSelect, useChange, useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

export const GOAL_TYPES = { daily: "Daily", weekly: "Weekly", subject_completion: "Subject completion", exam_preparation: "Exam preparation", skill: "Skill" };
export const METRICS = { manual: "I update it myself", study_minutes: "Minutes studied", assessments_completed: "Assessments completed", tasks_completed: "Tasks completed", topics_completed: "Topics completed" };
const UNITS = { manual: "done", study_minutes: "minutes", assessments_completed: "assessments", tasks_completed: "tasks", topics_completed: "topics" };
export const GOAL_STATUS = { not_started: ["neutral", "Not started"], in_progress: ["accent", "In progress"], completed: ["success", "Completed"], overdue: ["danger", "Overdue"] };
const options = (labels, empty) => [...(empty ? [{ value: "", label: empty }] : []), ...Object.entries(labels).map(([value, label]) => ({ value, label: Array.isArray(label) ? label[1] : label }))];

export const GoalProgress = ({ goal }) => <Progress label={`${goal.current_value} of ${goal.target_value} ${UNITS[goal.metric]}`} value={Math.min(100, Math.round((goal.current_value / goal.target_value) * 100))} />;

function GoalForm({ goal, onClose, onSaved }) {
  const { zone } = useWorkspace();
  const editing = !!goal?.id;
  const [type, setType] = useState(goal?.goal_type ?? "daily");
  const [metric, setMetric] = useState(goal?.metric ?? "study_minutes");
  const today = dayOf(Date.now(), zone);
  return (
    <FormDialog open onClose={onClose} title={editing ? "Edit goal" : "New goal"} onSave={async (form) => {
      const data = {
        title: form.get("title"), description: form.get("description"), subject_id: form.get("subject") || null, priority: form.get("priority"),
        target_value: Number(form.get("target")), start_date: form.get("start"), deadline: form.get("deadline") || null,
      };
      if (editing) await api.saveGoal(goal.id, { ...data, ...(metric === "manual" && { current_value: Number(form.get("current")) }) });
      else await api.createGoal({ ...data, goal_type: type, metric });
      onSaved();
    }}>
      <Input label="Title" name="title" defaultValue={goal?.title} maxLength={200} required />
      <Textarea label="Description" name="description" defaultValue={goal?.description} rows={2} maxLength={2000} />
      {!editing && <Select label="Type" value={type} onChange={(e) => setType(e.target.value)} options={options(GOAL_TYPES)} />}
      {!editing && <Select label="Progress" value={metric} onChange={(e) => setMetric(e.target.value)} options={options(METRICS)} hint={metric === "manual" ? "You enter the progress." : "Counted from your saved records between the start and the deadline."} />}
      <div className="grid grid-cols-2 gap-4">
        <Input label={`Target (${UNITS[metric]})`} name="target" type="number" min={1} max={100000} defaultValue={goal?.target_value ?? ""} required />
        {editing && metric === "manual" ? <Input label="Progress so far" name="current" type="number" min={0} max={100000} defaultValue={goal.current_value} required /> : <Select label="Priority" name="priority" defaultValue={goal?.priority ?? "medium"} options={priorityOptions} />}
      </div>
      {editing && metric === "manual" && <Select label="Priority" name="priority" defaultValue={goal.priority} options={priorityOptions} />}
      <SubjectSelect name="subject" defaultValue={goal?.subject_id ?? ""} current={goal?.subject_id} />
      <div className="grid grid-cols-2 gap-4">
        <Input label="Start" name="start" type="date" defaultValue={goal?.start_date ?? today} required />
        <Input label="Deadline" name="deadline" type="date" defaultValue={goal?.deadline ?? ""} hint={["daily", "weekly"].includes(type) ? "Empty uses the day or week." : "Optional."} />
      </div>
    </FormDialog>
  );
}

export default function Goals() {
  const [params] = useSearchParams();
  const subjectName = useSubjectName();
  const change = useChange();
  const [filters, setFilters] = useState({ page: 1, page_size: 12, status: params.get("status") ?? "" });
  const goals = useSearch(api.goals, filters);
  const [form, setForm] = useState(null);
  const [removing, setRemoving] = useState(null);
  const filter = (name) => (event) => setFilters((old) => ({ ...old, page: 1, [name]: event.target.value }));
  const apply = async (call, message) => { if (await change(call, message)) goals.reload(); };
  const filtered = filters.status || filters.subject_id || filters.goal_type;

  return (
    <>
      <PageHeader title="Learning Goals" description="Set a target and follow it. Most goals count themselves from your saved records." actions={<Button onClick={() => setForm({})}>New goal</Button>} />
      <div className="mb-5 grid gap-4 sm:grid-cols-3 lg:max-w-3xl">
        <Select label="Status" value={filters.status} onChange={filter("status")} options={options(GOAL_STATUS, "Any status")} />
        <Select label="Type" value={filters.goal_type ?? ""} onChange={filter("goal_type")} options={options(GOAL_TYPES, "All types")} />
        <SubjectSelect empty="All subjects" value={filters.subject_id ?? ""} onChange={filter("subject_id")} />
      </div>
      {goals.error ? <ErrorState error={goals.error} onRetry={goals.reload} /> : !goals.data ? <LoadingBlock label="Loading goals" /> : !goals.data.total ? <Card><EmptyState icon={Target} title={filtered ? "No goals match" : "No goals yet"} action={!filtered && <Button onClick={() => setForm({})}>Set a goal</Button>}>{filtered ? "Try other filters." : "For example, study 30 minutes today."}</EmptyState></Card> : (
        <>
          <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
            {goals.data.items.map((g) => (
              <Card as="li" key={g.id} className="flex flex-col">
                <div className="flex items-start justify-between gap-3"><h2 className="text-lg wrap-anywhere">{g.title}</h2><Badge tone={GOAL_STATUS[g.status][0]}>{GOAL_STATUS[g.status][1]}</Badge></div>
                {g.description && <p className="mt-1 text-sm text-muted wrap-anywhere">{g.description}</p>}
                <div className="mt-4"><GoalProgress goal={g} /></div>
                <p className="mt-3 text-sm text-muted">{[GOAL_TYPES[g.goal_type], `${PRIORITY[g.priority].label} priority`, subjectName(g.subject_id), g.deadline && `Due ${formatDay(g.deadline)}`, g.metric === "manual" ? "Updated by you" : "Counted automatically"].filter(Boolean).join(" · ")}</p>
                <div className="mt-auto flex flex-wrap items-center gap-1 pt-4">
                  {g.metric === "manual" && g.status !== "completed" && <><Button size="sm" variant="secondary" aria-label={`Add 1 to ${g.title}`} onClick={() => apply(() => api.saveGoal(g.id, { current_value: g.current_value + 1 }))}><Plus aria-hidden className="size-4" />1</Button><Button size="sm" variant="secondary" aria-label={`Complete ${g.title}`} onClick={() => apply(() => api.saveGoal(g.id, { current_value: g.target_value }), "Goal completed.")}><CheckCircle2 aria-hidden className="size-4" />Complete</Button></>}
                  <span className="ml-auto flex"><Button size="icon" variant="ghost" aria-label={`Edit ${g.title}`} onClick={() => setForm(g)}><Pencil aria-hidden className="size-4" /></Button><Button size="icon" variant="ghost" aria-label={`Delete ${g.title}`} onClick={() => setRemoving(g)}><Trash2 aria-hidden className="size-4" /></Button></span>
                </div>
              </Card>
            ))}
          </ul>
          <Pagination data={goals.data} onPage={(page) => setFilters({ ...filters, page })} />
        </>
      )}
      {form && <GoalForm goal={form} onClose={() => setForm(null)} onSaved={goals.reload} />}
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} title="Delete this goal?" confirmLabel="Delete" onConfirm={async () => { const g = removing; setRemoving(null); await apply(() => api.deleteGoal(g.id), "The goal was deleted."); }}>{removing?.title} will be removed. Your study records stay.</ConfirmDialog>
    </>
  );
}
