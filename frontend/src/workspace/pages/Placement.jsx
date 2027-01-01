import { FileText, Target, Trash2, TrendingDown, TrendingUp } from "lucide-react";
import { useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, ConfirmDialog, DataTable, ErrorState, FileUpload, Input, LoadingBlock, PageHeader, Progress, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useAction, useLoad } from "../../lib/useAsync";
import { FormDialog, useChange } from "../forms";
import { KINDS, scoreTone } from "../placement";
import PlacementRound from "../PlacementRound";
import { NeedsGemini } from "../shared";
import { useWorkspace } from "../WorkspaceContext";

const SAVED = "examprep-placement";
const readTarget = () => { try { return JSON.parse(localStorage.getItem(SAVED)) ?? {}; } catch { return {}; } };

function Profile({ data, target, setTarget, reload }) {
  const change = useChange();
  const [removing, setRemoving] = useState(false);
  const upload = useAction(async ([file]) => { await api.saveResume(file); reload(); });
  const { resume } = data;
  return (
    <Card as="section" aria-label="Your target" className="grid gap-6 lg:grid-cols-2">
      <div className="space-y-4">
        <h2 className="text-lg">Your target</h2>
        <Input label="Job role" value={target.role} maxLength={120} placeholder="For example, software developer" onChange={(e) => setTarget({ ...target, role: e.target.value })} />
        <Select label="Branch" value={target.track} onChange={(e) => setTarget({ ...target, track: e.target.value })} options={data.tracks.map((t) => ({ value: t, label: t }))} />
      </div>
      <div>
        <h2 className="mb-3 text-lg">Your resume</h2>
        {resume && <div className="mb-3 flex items-start gap-3 rounded-lg bg-sunken p-3 text-sm"><FileText aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" /><div className="min-w-0 flex-1"><p className="font-medium wrap-anywhere">{resume.filename}</p><p className="text-muted">{resume.words} words read</p><details><summary className="min-h-9 text-primary">Check the text</summary><p className="whitespace-pre-line wrap-anywhere">{resume.preview}</p></details></div><Button variant="ghost" size="icon" aria-label="Delete resume" onClick={() => setRemoving(true)}><Trash2 aria-hidden className="size-4" /></Button></div>}
        <FileUpload label={upload.loading ? "Reading…" : resume ? "Replace your resume" : "Upload your resume"} hint="PDF, DOCX or TXT" accept=".pdf,.docx,.txt" disabled={upload.loading} onFiles={upload.run} />
        {upload.error && <div className="mt-3"><ErrorState error={upload.error} /></div>}
        <p className="mt-2 text-sm text-muted">Interview rounds send its text to Google Gemini. Remove your address and phone number first if you do not want to share them.</p>
      </div>
      <ConfirmDialog open={removing} onClose={() => setRemoving(false)} title="Delete your resume?" confirmLabel="Delete" onConfirm={async () => { setRemoving(false); if (await change(api.deleteResume, "Your resume was deleted.")) reload(); }}>Finished rounds and their analysis stay.</ConfirmDialog>
    </Card>
  );
}

function Analysis({ data }) {
  const done = data.kinds.filter((k) => k.completed);
  if (!done.length) return <Card as="section" aria-label="Your analysis"><h2 className="text-lg">Your analysis</h2><p className="mt-2 text-sm text-muted">Finish a round to see your scores, weak areas and a practice plan here.</p></Card>;
  const Areas = ({ items, empty }) => (items.length ? <ul className="space-y-3">{items.map((a) => <li key={a.kind + a.name}><Progress label={`${a.name} (${KINDS[a.kind].title})`} value={a.score} /></li>)}</ul> : <p className="text-sm text-muted">{empty}</p>);
  return (
    <section aria-label="Your analysis">
      <h2 className="mb-4 text-xl">Your analysis</h2>
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-3">
        <Card><h3 className="text-base">Latest scores</h3><p className="mt-1 font-display text-3xl font-semibold">{data.average}%</p><p className="mb-4 text-sm text-muted">Average of {done.length} of 7 round types</p><ul className="divide-y divide-line text-sm">{done.map((k) => <li key={k.kind} className="flex items-center justify-between gap-3 py-2"><span>{k.title}</span><span className="flex items-center gap-2 font-semibold">{k.change ? <span className={`flex items-center gap-1 text-xs ${k.change > 0 ? "text-success" : "text-danger"}`}>{k.change > 0 ? <TrendingUp aria-hidden className="size-4" /> : <TrendingDown aria-hidden className="size-4" />}{k.change > 0 ? "+" : ""}{k.change}</span> : null}{k.latest}%</span></li>)}</ul></Card>
        <Card><h3 className="mb-4 text-base">Needs work</h3><Areas items={data.weakest} empty="No area is below 70%." /></Card>
        <Card><h3 className="mb-4 text-base">Strong areas</h3><Areas items={data.strongest} empty="No area has reached 70% yet." /></Card>
      </div>
      {data.plan.length > 0 && <Card className="mt-6"><h3 className="flex items-center gap-2 text-base"><Target aria-hidden className="size-5 text-primary" />What to practise next</h3><ol className="mt-3 divide-y divide-line">{data.plan.map((p) => <li key={p.kind + p.area} className="py-3 text-sm leading-6"><p className="font-semibold">{p.area} <span className="font-normal text-muted">in {KINDS[p.kind].title}, {p.score}%</span></p><p>{p.advice}</p>{p.practice && <p className="text-muted">Practice: {p.practice}</p>}</li>)}</ol></Card>}
    </section>
  );
}

export default function Placement() {
  const { status, rewards, zone } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const overview = useLoad(api.placement);
  const [saved, setSaved] = useState(readTarget);
  const [topic, setTopic] = useState(false);
  const [removing, setRemoving] = useState(null);
  const change = useChange();
  const { data } = overview;
  const target = { role: saved.role ?? "", track: data?.tracks.includes(saved.track) ? saved.track : data?.tracks[0] };
  const setTarget = (next) => { setSaved(next); localStorage.setItem(SAVED, JSON.stringify(next)); };
  const refresh = () => { overview.reload(); rewards.reload(); };
  const begin = async (kind, extra) => { const round = await api.startRound({ kind, ...target, ...extra }); overview.reload(); setParams({ round: round.id }); window.scrollTo({ top: 0 }); };
  const start = useAction(begin);
  const [starting, setStarting] = useState(null);
  const open = params.get("round");
  if (open) return <PlacementRound key={open} id={open} onBack={() => { setParams({}); refresh(); }} onChange={refresh} />;

  const header = <PageHeader title="Placement Prep" description="Practise every round of a campus placement and see what to improve." />;
  if (overview.error) return <>{header}<ErrorState error={overview.error} onRetry={overview.reload} /></>;
  if (!data) return <>{header}<LoadingBlock label="Loading placement preparation" rows={6} /></>;
  const ai = status.data?.ai_configured;

  return (
    <>
      {header}
      <NeedsGemini>The group discussion and the interviews need Google Gemini. Both tests work without it.</NeedsGemini>
      <div className="space-y-8">
        <Profile data={data} target={target} setTarget={setTarget} reload={overview.reload} />
        <section aria-label="Rounds">
          <h2 className="mb-4 text-xl">Rounds</h2>
          {start.error && <div className="mb-4"><ErrorState error={start.error} /></div>}
          <ol className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
            {data.kinds.map((k, i) => {
              const { icon: Icon, text, ai: needsAi, resume } = KINDS[k.kind];
              const blocked = needsAi && !ai ? "Needs Gemini" : resume && !data.resume ? "Needs your resume" : null;
              return <Card as="li" key={k.kind} className="flex flex-col"><div className="flex items-start justify-between"><Icon aria-hidden className="size-6 text-primary" />{k.latest === null ? <span className="text-sm text-muted">Round {i + 1}</span> : <Badge tone={scoreTone(k.latest)}>Latest {k.latest}%</Badge>}</div><h3 className="mt-3 text-base">{k.title}</h3><p className="mt-1 mb-4 flex-1 text-sm leading-6 text-muted">{text}</p><Button size="sm" className="self-start" variant={blocked ? "secondary" : "primary"} disabled={!!blocked || start.loading} loading={start.loading && starting === k.kind} aria-label={`${k.completed ? "Practise" : "Start"} ${k.title}${blocked ? `, ${blocked.toLowerCase()}` : ""}`} onClick={() => { if (k.kind === "gd") setTopic(true); else { setStarting(k.kind); start.run(k.kind); } }}>{blocked ?? (k.completed ? "Practise again" : "Start")}</Button></Card>;
            })}
          </ol>
        </section>
        <Analysis data={data} />
        {data.rounds.length > 0 && <Card as="section" aria-label="Your rounds"><h2 className="mb-3 text-lg">Your rounds</h2><DataTable caption="Your rounds" rows={data.rounds} columns={[
          { key: "title", label: "Round", render: (r) => <span className="font-medium">{r.title}</span> },
          { key: "date", label: "Date", render: (r) => formatMoment(r.completed_at ?? r.started_at, zone) },
          { key: "score", label: "Score", render: (r) => (r.score === null ? <Badge tone="warning">In progress</Badge> : `${r.score}%`) },
          { key: "actions", label: "Actions", render: (r) => <span className="flex items-center"><Button variant="secondary" size="sm" aria-label={`${r.status === "open" ? "Continue" : "Analysis of"} ${r.title}`} onClick={() => setParams({ round: r.id })}>{r.status === "open" ? "Continue" : "Analysis"}</Button><Button variant="ghost" size="icon" aria-label={`Delete ${r.title}`} onClick={() => setRemoving(r)}><Trash2 aria-hidden className="size-4" /></Button></span> },
        ]} /></Card>}
      </div>
      <FormDialog open={topic} onClose={() => setTopic(false)} title="Group discussion" saveLabel="Start" onSave={(form) => begin("gd", { topic: form.get("topic") })}>
        <Input label="Topic" name="topic" maxLength={300} hint="Leave it empty to get a topic, as in a real round." />
      </FormDialog>
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} title="Delete this round?" confirmLabel="Delete" onConfirm={async () => { const r = removing; setRemoving(null); if (await change(() => api.deleteRound(r.id), "The round was deleted.")) overview.reload(); }}>{removing?.title} and its analysis will be removed. Your points stay.</ConfirmDialog>
    </>
  );
}
