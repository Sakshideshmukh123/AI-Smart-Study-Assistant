import { CheckCircle2, Circle, ExternalLink, Play, PlayCircle } from "lucide-react";
import { useCallback, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, EmptyState, ErrorState, LoadingBlock, PageHeader, Progress, Tabs } from "../../components/ui";
import { api } from "../../lib/api";
import { useLoad } from "../../lib/useAsync";
import { SubjectSelect, useChange } from "../forms";
import { searchUrl, useLectures } from "../useLectures";
import { useWorkspace } from "../WorkspaceContext";

/** YouTube is contacted only after the student presses play. */
function Player({ video, playlist }) {
  const [playing, setPlaying] = useState(false);
  const [id, title] = video;
  if (playlist.external) return <div className="flex aspect-video items-center justify-center rounded-xl bg-sunken p-6 text-center"><div><p className="mb-4 text-sm text-muted">This channel allows its videos only on YouTube.</p><Button href={`https://www.youtube.com/watch?v=${id}`} target="_blank" rel="noreferrer"><ExternalLink aria-hidden className="size-4" />Watch on YouTube</Button></div></div>;
  if (!playing) return <button type="button" onClick={() => setPlaying(true)} className="flex aspect-video w-full flex-col items-center justify-center gap-3 rounded-xl bg-slate-900 p-6 text-white hover:bg-slate-800"><PlayCircle aria-hidden className="size-14" /><span className="font-medium">Play the lecture</span><span className="text-sm text-slate-300">Plays from YouTube</span></button>;
  return <iframe className="aspect-video w-full rounded-xl" src={`https://www.youtube-nocookie.com/embed/${id}?autoplay=1&rel=0`} title={title} allow="accelerometer; autoplay; encrypted-media; gyroscope; picture-in-picture; fullscreen" referrerPolicy="strict-origin-when-cross-origin" allowFullScreen />;
}

function Lectures({ subject }) {
  const [params, setParams] = useSearchParams();
  const { rewards } = useWorkspace();
  const change = useChange();
  const lectures = useLectures(subject.name);
  const watched = useLoad(api.watchedVideos);
  const detail = useLoad(useCallback(() => api.subject(subject.id), [subject.id]));
  if (lectures.error || watched.error) return <ErrorState error={lectures.error ?? watched.error} onRetry={() => { lectures.reload(); watched.reload(); }} />;
  if (lectures.loading || !watched.data) return <LoadingBlock label="Loading the lectures" rows={6} />;

  const all = lectures.playlists.flatMap((playlist) => playlist.videos.map((video) => ({ video, playlist })));
  const seen = new Set(watched.data);
  const wanted = params.get("video");
  const current = all.find((v) => v.video[0] === wanted) ?? all.find((v) => !seen.has(v.video[0])) ?? all[0];
  const show = (id) => { setParams({ subject: subject.id, video: id }, { replace: true }); window.scrollTo({ top: 0 }); };
  const mark = async (id, value) => { if (await change(() => api.setWatched(id, value), value ? "Marked as watched." : undefined)) { watched.reload(); rewards.reload(); } };
  const count = all.filter((v) => seen.has(v.video[0])).length;
  const topics = detail.data?.topics ?? [];
  const row = "flex min-h-11 w-full items-center gap-2 rounded-lg px-2 py-1.5 text-left text-sm hover:bg-sunken";

  const byTopic = topics.length ? (
    <ul className="max-h-[34rem] overflow-y-auto">{topics.map((t) => {
      const id = lectures.topics[t.title];
      return <li key={t.id}>{id ? <button type="button" onClick={() => show(id)} className={row}>{seen.has(id) ? <CheckCircle2 aria-label="Watched" className="size-4 shrink-0 text-success" /> : <Play aria-hidden className="size-4 shrink-0 text-primary" />}<span className="min-w-0 flex-1 wrap-anywhere">{t.title}</span></button> : <a href={searchUrl(t.title, subject.name)} target="_blank" rel="noreferrer" className={`${row} text-muted`}><ExternalLink aria-hidden className="size-4 shrink-0" /><span className="min-w-0 flex-1 wrap-anywhere">{t.title}</span><span className="text-xs">Find on YouTube</span></a>}</li>;
    })}</ul>
  ) : <p className="text-sm text-muted">This subject has no topics yet.</p>;
  if (!all.length) return <Card><EmptyState icon={PlayCircle} title="No lecture list for this subject yet" action={<Button href={searchUrl(subject.name, "engineering lectures")} target="_blank" rel="noreferrer"><ExternalLink aria-hidden className="size-4" />Find on YouTube</Button>}>Lists are ready for most subjects of the university list. For this one, search by subject or by topic.</EmptyState><div className="mt-4">{byTopic}</div></Card>;

  const [id, title] = current.video;
  return (
    <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1.6fr)_minmax(0,1fr)]">
      <Card>
        <Player key={id} video={current.video} playlist={current.playlist} />
        <h2 className="mt-4 text-lg wrap-anywhere">{title}</h2>
        <p className="mt-1 text-sm text-muted">{[current.playlist.title, current.playlist.channel].filter(Boolean).join(" · ")}</p>
        <div className="mt-4 flex flex-wrap gap-3">
          <Button variant={seen.has(id) ? "secondary" : "primary"} aria-pressed={seen.has(id)} onClick={() => mark(id, !seen.has(id))}>{seen.has(id) ? <CheckCircle2 aria-hidden className="size-4 text-success" /> : <Circle aria-hidden className="size-4" />}{seen.has(id) ? "Watched" : "Mark as watched"}</Button>
          <Button variant="ghost" href={`https://www.youtube.com/watch?v=${id}`} target="_blank" rel="noreferrer"><ExternalLink aria-hidden className="size-4" />Open on YouTube</Button>
        </div>
      </Card>
      <Card>
        <Progress label={`${count} of ${all.length} lectures watched`} value={Math.round((count / all.length) * 100)} />
        <div className="mt-4">
          <Tabs label="Lectures" tabs={[
            { id: "topics", label: "By topic", content: byTopic },
            { id: "all", label: "All lectures", content: <ol className="max-h-[34rem] overflow-y-auto">{all.map(({ video: [v, name] }, i) => <li key={`${v}${i}`}><button type="button" onClick={() => show(v)} aria-current={v === id || undefined} className={`${row} ${v === id ? "bg-primary-soft text-primary" : ""}`}>{seen.has(v) ? <CheckCircle2 aria-label="Watched" className="size-4 shrink-0 text-success" /> : <span aria-hidden className="w-4 shrink-0 text-center text-xs text-muted">{i + 1}</span>}<span className="min-w-0 flex-1 wrap-anywhere">{name}</span></button></li>)}</ol> },
          ]} />
        </div>
      </Card>
    </div>
  );
}

export default function Videos() {
  const { subjects } = useWorkspace();
  const [params, setParams] = useSearchParams();
  const active = subjects.data?.filter((s) => s.status === "active") ?? [];
  const subject = subjects.data?.find((s) => s.id === params.get("subject")) ?? active[0];
  return (
    <>
      <PageHeader title="Video Lectures" description="Free lectures from YouTube teachers, matched to your topics. They are made by their channels, not by your university." />
      {subjects.error ? <ErrorState error={subjects.error} onRetry={subjects.reload} /> : !subjects.data ? <LoadingBlock label="Loading subjects" /> : !subject ? <Card><EmptyState icon={PlayCircle} title="Add a subject first" action={<Button to="/student/subjects">Add subjects</Button>}>Each subject has its own lectures.</EmptyState></Card> : (
        <>
          <div className="mb-5 flex max-w-sm items-end gap-3"><div className="flex-1"><SubjectSelect empty="Choose a subject" value={subject.id} current={subject.id} onChange={(e) => setParams(e.target.value ? { subject: e.target.value } : {})} /></div></div>
          <Lectures key={subject.id} subject={subject} />
        </>
      )}
      <p className="mt-6 text-sm text-muted"><Badge>Note</Badge> Playing a video sends your request to YouTube. Channels can change or remove their videos.</p>
    </>
  );
}
