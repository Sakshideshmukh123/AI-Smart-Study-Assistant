import { Archive, ArchiveRestore, BookMarked, CheckCircle2, Circle, Pencil, PlayCircle, Trash2 } from "lucide-react";
import { useCallback, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, ConfirmDialog, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, Progress, Select, Textarea } from "../../components/ui";
import { api } from "../../lib/api";
import { formatDay } from "../../lib/dates";
import { BRANCHES } from "../../lib/engineering";
import { UNIVERSITY } from "../../lib/semesters";
import { useLoad } from "../../lib/useAsync";
import { QUIZ_LEVELS } from "../evidence";
import { useLectures } from "../useLectures";
import { FormDialog, PRIORITY, priorityOptions, useChange } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const share = (s) => (s.total_topics ? Math.round((s.completed_topics / s.total_topics) * 100) : 0);
export const accuracyText = (a) => (a.percent === null ? (a.answered ? `Too few answers (${a.answered})` : "Not tested") : `${a.percent}% right`);
const Level = ({ accuracy }) => <Badge tone={QUIZ_LEVELS[accuracy.level].tone}>{QUIZ_LEVELS[accuracy.level].label}</Badge>;

function SubjectForm({ subject, open, onClose, onSaved }) {
  return (
    <FormDialog open={open} onClose={onClose} title={subject ? "Edit subject" : "New subject"} onSave={async (form) => {
      const data = { name: form.get("name"), description: form.get("description"), priority: form.get("priority"), target_date: form.get("target_date") || null };
      onSaved(await (subject ? api.saveSubject(subject.id, data) : api.createSubject(data)));
    }}>
      <Input label="Name" name="name" defaultValue={subject?.name} maxLength={120} required />
      <Textarea label="Description" name="description" defaultValue={subject?.description} maxLength={2000} rows={3} />
      <Select label="Priority" name="priority" defaultValue={subject?.priority ?? "medium"} options={priorityOptions} />
      <Input label="Target date" name="target_date" type="date" defaultValue={subject?.target_date ?? ""} hint="Optional. For example, your exam date." />
    </FormDialog>
  );
}

/** Subjects of the university, by branch and semester. Each one is copied, so the student can change its topics. */
function SubjectPicker({ open, onClose }) {
  const { subjects } = useWorkspace();
  const [branch, setBranch] = useState(BRANCHES[0].branch);
  const [semester, setSemester] = useState(1);
  const [chosen, setChosen] = useState([]);
  const have = new Set((subjects.data ?? []).map((s) => s.name.toLowerCase()));
  const close = () => { setChosen([]); onClose(); };
  const pick = (name) => setChosen((all) => (all.includes(name) ? all.filter((n) => n !== name) : [...all, name]));
  const add = async () => {
    if (!chosen.length) throw new Error("Choose at least one subject.");
    try {
      const all = new Map(BRANCHES.flatMap((b) => b.semesters.flatMap((s) => s.subjects)).map((s) => [s.name, s]));
      for (const { name, topics } of chosen.map((name) => all.get(name))) {
        await api.createSubject({ name, topics });
        setChosen((all) => all.filter((n) => n !== name));
      }
    } finally {
      subjects.reload();
    }
  };
  const { semesters } = BRANCHES.find((b) => b.branch === branch);
  const listed = (semesters[semester - 1] ?? semesters[0]).subjects;
  return (
    <FormDialog open={open} onClose={close} title="Add engineering subjects" onSave={add} saveLabel={chosen.length ? `Add ${chosen.length} ${chosen.length === 1 ? "subject" : "subjects"}` : "Add subjects"}>
      <Select label="Branch" value={branch} onChange={(e) => setBranch(e.target.value)} options={BRANCHES.map((b) => ({ value: b.branch, label: b.branch }))} />
      <Select label="Semester" value={Math.min(semester, semesters.length)} onChange={(e) => setSemester(Number(e.target.value))} options={semesters.map((s) => ({ value: s.semester, label: `Semester ${s.semester}` }))} />
      <fieldset>
        <legend className="mb-2 text-sm font-medium">Subjects</legend>
        <ul className="divide-y divide-line rounded-lg border border-line">
          {listed.map(({ name, topics }) => {
            const added = have.has(name.toLowerCase());
            return (
              <li key={name}>
                <label className={`flex min-h-11 items-center gap-3 px-3 py-2 text-sm ${added ? "text-muted" : "cursor-pointer hover:bg-sunken"}`}>
                  <input type="checkbox" className="size-4 accent-brand" checked={chosen.includes(name)} disabled={added} onChange={() => pick(name)} />
                  <span className="flex-1">{name}</span><span className="text-muted">{added ? "Added" : `${topics.length} topics`}</span>
                </label>
              </li>
            );
          })}
        </ul>
      </fieldset>
      <p className="text-sm text-muted">From the published NEP syllabus of {UNIVERSITY}. Core theory subjects only. Electives are not listed, so create those yourself, and check changes with your college.</p>
    </FormDialog>
  );
}

function Detail({ id, onBack }) {
  const { documents, subjects } = useWorkspace();
  const change = useChange();
  const detail = useLoad(useCallback(() => api.subject(id), [id]));
  const [editing, setEditing] = useState(false);
  const [topic, setTopic] = useState(null);
  const [removing, setRemoving] = useState(null);
  const refresh = () => { detail.reload(); subjects.reload(); documents.reload(); };
  const apply = async (call, message) => { if (await change(call, message)) refresh(); };
  const s = detail.data;
  const lectures = useLectures(s?.name);
  if (detail.error) return <><Button variant="secondary" onClick={onBack} className="mb-5">All subjects</Button><ErrorState error={detail.error} onRetry={detail.reload} /></>;
  if (!s) return <LoadingBlock label="Loading the subject" rows={6} />;

  const files = (documents.data ?? []).filter((d) => d.subject_id === id);
  const others = (documents.data ?? []).filter((d) => d.subject_id !== id);
  const syllabi = files.filter((d) => d.category === "syllabus" && d.status === "ready");
  const remove = async () => {
    const isSubject = removing === s;
    const done = await change(() => (isSubject ? api.deleteSubject(id) : api.deleteTopic(removing.id)), `${isSubject ? s.name : removing.title} was deleted.`);
    setRemoving(null);
    if (!done) return;
    if (isSubject) { subjects.reload(); documents.reload(); onBack(); } else refresh();
  };

  return (
    <>
      <PageHeader title={s.name} description={s.description} actions={
        <>
          <Button variant="secondary" onClick={onBack}>All subjects</Button>
          <Button to={`/student/videos?subject=${id}`} variant="secondary">Lectures</Button>
          <Button to={`/student/evidence?subject=${id}`} variant="secondary">Past papers</Button>
          <Button to={`/student/assessments?subject=${id}`}>Take a quiz</Button>
          <Button variant="secondary" onClick={() => setEditing(true)}><Pencil aria-hidden className="size-4" />Edit</Button>
          <Button variant="secondary" onClick={() => apply(() => api.saveSubject(id, { status: s.status === "active" ? "archived" : "active" }), s.status === "active" ? "Subject archived." : "Subject restored.")}>{s.status === "active" ? <Archive aria-hidden className="size-4" /> : <ArchiveRestore aria-hidden className="size-4" />}{s.status === "active" ? "Archive" : "Restore"}</Button>
          <Button variant="ghost" size="icon" aria-label="Delete subject" onClick={() => setRemoving(s)}><Trash2 aria-hidden className="size-4" /></Button>
        </>
      } />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
        <Card>
          <h2 className="text-lg">Topics</h2>
          <p className="mt-1 mb-4 text-sm text-muted">Ticking a topic means you studied it. The level beside it comes only from your quiz answers.{!syllabi.length && " Quizzes and past papers use these topics until you upload a syllabus."}</p>
          {s.topics.length ? (
            <ul className="divide-y divide-line">
              {s.topics.map((t) => (
                <li key={t.id} className="flex items-center gap-2 py-1.5">
                  <Button variant="ghost" size="icon" aria-pressed={!!t.completed_at} aria-label={`${t.title} completed`} onClick={() => apply(() => api.saveTopic(t.id, { is_completed: !t.completed_at }))}>{t.completed_at ? <CheckCircle2 aria-hidden className="size-5 text-success" /> : <Circle aria-hidden className="size-5" />}</Button>
                  <div className="min-w-0 flex-1 text-sm"><p className="font-medium wrap-anywhere">{t.title}</p>{t.description && <p className="text-muted wrap-anywhere">{t.description}</p>}</div>
                  {lectures.topics[t.title] && <Button to={`/student/videos?subject=${id}&video=${lectures.topics[t.title]}`} variant="ghost" size="icon" aria-label={`Watch a lecture on ${t.title}`}><PlayCircle aria-hidden className="size-4 text-primary" /></Button>}
                  <span title={accuracyText(t.accuracy)}><Level accuracy={t.accuracy} /></span>
                  <Button variant="ghost" size="icon" aria-label={`Edit ${t.title}`} onClick={() => setTopic(t)}><Pencil aria-hidden className="size-4" /></Button>
                  <Button variant="ghost" size="icon" aria-label={`Delete ${t.title}`} onClick={() => setRemoving(t)}><Trash2 aria-hidden className="size-4" /></Button>
                </li>
              ))}
            </ul>
          ) : <p className="text-sm text-muted">No topics yet. Add them yourself, or read them from a syllabus.</p>}
          <div className="mt-5 flex flex-wrap gap-3">
            <Button variant="secondary" onClick={() => setTopic({})}>Add topic</Button>
            {syllabi.map((d) => <Button key={d.id} variant="secondary" onClick={() => apply(() => api.importTopics(id, d.id), `Topics were read from ${d.filename}.`)}>Read topics from {d.filename}</Button>)}
          </div>
        </Card>
        <div className="space-y-6">
          <Card className="space-y-4">
            <Progress label={`${s.completed_topics} of ${s.total_topics} topics completed`} value={share(s)} />
            <dl className="space-y-3 text-sm">
              {[["Level", <Level key="l" accuracy={s.accuracy} />], ["Quiz answers", accuracyText(s.accuracy)], ["Priority", PRIORITY[s.priority].label], ["Target date", s.target_date ? formatDay(s.target_date) : "Not set"], ["Notes", s.notes], ["Quizzes", s.assessments]].map(([name, value]) => <div key={name} className="flex justify-between gap-3"><dt className="text-muted">{name}</dt><dd className="text-right font-medium">{value}</dd></div>)}
            </dl>
          </Card>
          <Card>
            <h2 className="mb-3 text-lg">Documents</h2>
            <ul className="mb-4 divide-y divide-line text-sm">{files.map((d) => <li key={d.id} className="flex items-center gap-2 py-1"><span className="min-w-0 flex-1 truncate" title={d.filename}>{d.filename}</span><Button variant="ghost" size="sm" aria-label={`Remove ${d.filename} from this subject`} onClick={() => apply(() => api.saveDocument(d.id, { subject_id: null }))}>Remove</Button></li>)}</ul>
            {others.length ? <Select label="Add a document" value="" onChange={(e) => apply(() => api.saveDocument(e.target.value, { subject_id: id }))} options={[{ value: "", label: "Choose…" }, ...others.map((d) => ({ value: d.id, label: d.filename }))]} /> : !files.length && <Button to={`/student/knowledge-library?subject=${id}`} variant="secondary">Add documents</Button>}
          </Card>
        </div>
      </div>
      <SubjectForm subject={s} open={editing} onClose={() => setEditing(false)} onSaved={refresh} />
      <FormDialog open={!!topic} onClose={() => setTopic(null)} title={topic?.id ? "Edit topic" : "New topic"} onSave={async (form) => {
        const data = { title: form.get("title"), description: form.get("description") };
        await (topic.id ? api.saveTopic(topic.id, data) : api.addTopic(id, data));
        refresh();
      }}>
        <Input label="Topic" name="title" defaultValue={topic?.title} maxLength={200} required />
        <Textarea label="Description" name="description" defaultValue={topic?.description} maxLength={2000} rows={3} />
      </FormDialog>
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} onConfirm={remove} title={removing === s ? "Delete this subject?" : "Delete this topic?"} confirmLabel="Delete">
        {removing === s ? "The subject and its topics will be removed. Documents, notes and results stay, without a subject. To keep everything, archive it instead." : `${removing?.title} will be removed from this subject. Your quiz answers stay.`}
      </ConfirmDialog>
    </>
  );
}

export default function Subjects() {
  const { subjects } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const [creating, setCreating] = useState(false);
  const [picking, setPicking] = useState(false);
  const [status, setStatus] = useState("active");
  const open = params.get("subject");
  if (open) return <Detail key={open} id={open} onBack={() => setParams({})} />;
  const shown = subjects.data?.filter((s) => s.status === status);

  return (
    <>
      <PageHeader title="Subjects" description="Your engineering subjects, with their topics, documents and results." actions={<><Button variant="secondary" onClick={() => setCreating(true)}>Create my own</Button><Button onClick={() => setPicking(true)}>Add engineering subjects</Button></>} />
      <div className="mb-5 max-w-44"><Select label="Show" value={status} onChange={(e) => setStatus(e.target.value)} options={[{ value: "active", label: "Active" }, { value: "archived", label: "Archived" }]} /></div>
      {subjects.error ? <ErrorState error={subjects.error} onRetry={subjects.reload} /> : !shown ? <LoadingBlock label="Loading subjects" /> : !shown.length ? <Card><EmptyState icon={BookMarked} title={status === "active" ? "No subjects yet" : "Nothing archived"} action={status === "active" && <Button onClick={() => setPicking(true)}>Choose from the list</Button>}>{status === "active" ? "Choose your branch and add the subjects of this semester." : "Archived subjects keep their records and are hidden elsewhere."}</EmptyState></Card> : (
        <ul className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {shown.map((s) => (
            <li key={s.id}>
              <button type="button" onClick={() => setParams({ subject: s.id })} className="h-full w-full rounded-xl border border-line bg-surface p-5 text-left shadow-xs transition-colors hover:border-primary">
                <span className="flex items-start justify-between gap-3"><span className="font-display text-lg font-semibold wrap-anywhere">{s.name}</span><Badge tone={PRIORITY[s.priority].tone}>{PRIORITY[s.priority].label}</Badge></span>
                <span className="mt-4 block"><Progress label={`${s.completed_topics} of ${s.total_topics} topics`} value={share(s)} /></span>
                <span className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-muted"><Level accuracy={s.accuracy} /><span>{s.documents} {s.documents === 1 ? "document" : "documents"}</span>{s.target_date && <span>Target {formatDay(s.target_date)}</span>}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <SubjectPicker open={picking} onClose={() => setPicking(false)} />
      <SubjectForm open={creating} onClose={() => setCreating(false)} onSaved={(s) => { subjects.reload(); setParams({ subject: s.id }); }} />
    </>
  );
}
