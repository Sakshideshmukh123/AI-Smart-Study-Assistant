import { Bell, Pause, Play, RotateCcw, Square } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Button, Card, ConfirmDialog, DataTable, ErrorState, Input, LoadingBlock, PageHeader } from "../../components/ui";
import { useToast } from "../../context/ToastContext";
import { api } from "../../lib/api";
import { formatMinutes, formatMoment } from "../../lib/dates";
import { useLoad } from "../../lib/useAsync";
import { Pagination, SubjectSelect, useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const DEFAULTS = { focus: 25, short: 5, long: 15 };
const LIMITS = { focus: 240, short: 60, long: 120 };
const LABELS = { focus: "Focus", short: "Short break", long: "Long break" };
const LONG_AFTER = 4; // focus sessions

/** A value kept in this browser, so that it survives a refresh. */
function useStored(key, initial) {
  const [value, setValue] = useState(() => {
    try { return JSON.parse(localStorage.getItem(key)) ?? initial; } catch { return initial; }
  });
  const save = useCallback((next) => {
    setValue(next);
    try { localStorage.setItem(key, JSON.stringify(next)); } catch { /* Private windows can refuse storage. The timer still works. */ }
  }, [key]);
  return [value, save];
}

function notify(text) {
  try {
    if (window.Notification?.permission === "granted") new Notification("ExamPrep AI", { body: text });
  } catch { /* Some phones allow notifications only from an installed app. */ }
}
const clock = (seconds) => `${String(Math.floor(seconds / 60)).padStart(2, "0")}:${String(seconds % 60).padStart(2, "0")}`;

export default function Focus() {
  const { zone } = useWorkspace();
  const toast = useToast();
  const subjectName = useSubjectName();
  const [settings, setSettings] = useStored("examprep-focus", DEFAULTS);
  const [pause, setPause] = useStored("examprep-break", null); // { kind, endsAt }
  const [finished, setFinished] = useStored("examprep-focus-count", 0);
  const [subject, setSubject] = useState("");
  const [page, setPage] = useState(1);
  const history = useLoad(useCallback(() => api.sessions({ page, page_size: 8 }), [page]));
  // The server keeps the time. `at` is when its answer arrived, so the page can count on from there.
  const [timer, setTimer] = useState({ loading: true });
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [resetting, setResetting] = useState(false);
  const [, tick] = useState(0);
  const [permission, setPermission] = useState(() => window.Notification?.permission ?? "unsupported");
  const ending = useRef(null);

  const receive = useCallback((session) => setTimer({ session, at: Date.now() }), []);
  const sync = useCallback(async () => {
    try { receive(await api.openSession()); } catch (error) { setTimer((old) => (old.session ? old : { error })); }
  }, [receive]);
  useEffect(() => {
    sync();
    const visible = () => document.visibilityState === "visible" && sync();
    document.addEventListener("visibilitychange", visible);
    return () => document.removeEventListener("visibilitychange", visible);
  }, [sync]);

  const { session } = timer;
  const left = session ? Math.max(0, Math.ceil(session.planned_minutes * 60 - session.active_seconds - (session.status === "running" ? (Date.now() - timer.at) / 1000 : 0))) : 0;
  const breakLeft = pause ? Math.max(0, Math.ceil((pause.endsAt - Date.now()) / 1000)) : 0;
  const counting = session?.status === "running" || !!pause;
  useEffect(() => {
    if (!counting) return undefined;
    const interval = setInterval(() => tick((n) => n + 1), 500);
    return () => clearInterval(interval);
  }, [counting]);

  const change = async (action) => {
    setBusy(true);
    try {
      const next = await api.changeSession(session.id, action);
      if (action === "complete") {
        receive(null);
        setFinished(finished + 1);
        setMessage(`Focus session finished. ${formatMinutes(Math.round(next.active_seconds / 60))} saved. Time for a break.`);
        history.reload();
      } else {
        receive(next);
        setMessage({ pause: "Paused.", resume: "Running again.", discard: "The session was discarded." }[action]);
      }
      setBusy(false);
      return true;
    } catch (error) {
      toast(error.message, "error");
      await sync(); // It may have been changed in another tab.
      setBusy(false);
      return false;
    }
  };
  const start = async () => {
    setBusy(true);
    setPause(null);
    try {
      receive(await api.startSession({ planned_minutes: settings.focus, subject_id: subject || null }));
      setMessage("Focus session started.");
    } catch (error) {
      toast(error.message, "error");
      await sync();
    }
    setBusy(false);
  };
  const startBreak = (kind) => { setPause({ kind, endsAt: Date.now() + settings[kind] * 60_000 }); setMessage(`${LABELS[kind]} started.`); };

  const over = session?.status === "running" && left === 0;
  const breakOver = pause && breakLeft === 0;
  useEffect(() => {
    if (!over || ending.current === session.id) return;
    ending.current = session.id;
    change("complete").then((saved) => saved && notify("Focus session finished. Time for a break."));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the time is up
  }, [over]);
  useEffect(() => {
    if (!breakOver) return;
    setPause(null);
    setMessage("The break is over.");
    notify("The break is over.");
  }, [breakOver, setPause]);

  const kind = finished > 0 && finished % LONG_AFTER === 0 ? "long" : "short";
  const shown = session ? left : pause ? breakLeft : settings.focus * 60;
  const total = session ? session.planned_minutes * 60 : pause ? settings[pause.kind] * 60 : 1;
  const state = session ? (session.status === "paused" ? "Paused" : `Focus${subjectName(session.subject_id) ? `: ${subjectName(session.subject_id)}` : ""}`) : pause ? LABELS[pause.kind] : "Ready";

  return (
    <>
      <PageHeader title="Focus Mode" description="Study in timed blocks. Finished sessions count in your study time, goals and streak." />
      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-[minmax(0,1fr)_320px]">
        <Card as="section" aria-label="Timer" className="flex flex-col items-center py-10 text-center">
          {timer.loading ? <LoadingBlock label="Loading the timer" /> : timer.error ? <ErrorState error={timer.error} onRetry={sync} /> : (
            <>
              <p className="font-medium text-muted wrap-anywhere">{state}</p>
              <p role="timer" aria-label={`${Math.floor(shown / 60)} minutes ${shown % 60} seconds left`} className="my-4 font-display text-7xl font-semibold tabular-nums sm:text-8xl">{clock(shown)}</p>
              <div aria-hidden className="h-2 w-full max-w-sm overflow-hidden rounded-full bg-sunken"><div className="h-full rounded-full bg-brand" style={{ width: session || pause ? `${100 - (shown / total) * 100}%` : 0 }} /></div>
              <div className="mt-8 flex flex-wrap justify-center gap-3">
                {session ? (
                  <>
                    <Button size="lg" disabled={busy} onClick={() => change(session.status === "running" ? "pause" : "resume")}>{session.status === "running" ? <Pause aria-hidden className="size-5" /> : <Play aria-hidden className="size-5" />}{session.status === "running" ? "Pause" : "Resume"}</Button>
                    <Button size="lg" variant="secondary" disabled={busy || session.planned_minutes * 60 - left < 60} onClick={() => change("complete")}><Square aria-hidden className="size-4" />Finish now</Button>
                    <Button size="lg" variant="ghost" disabled={busy} onClick={() => setResetting(true)}><RotateCcw aria-hidden className="size-4" />Reset</Button>
                  </>
                ) : (
                  <>
                    <Button size="lg" loading={busy} onClick={start}><Play aria-hidden className="size-5" />Start focus</Button>
                    {pause ? <Button size="lg" variant="secondary" onClick={() => { setPause(null); setMessage("Break ended."); }}>End break</Button> : ["short", "long"].map((k) => <Button key={k} size="lg" variant="secondary" className={k === kind && finished > 0 ? "border-primary" : ""} onClick={() => startBreak(k)}>{LABELS[k]}</Button>)}
                  </>
                )}
              </div>
              {session && <p className="mt-4 text-sm text-muted">Finish saves the time so far, from one minute. Reset discards it.</p>}
            </>
          )}
          <p role="status" className="mt-4 min-h-6 text-sm">{message}</p>
        </Card>
        <Card className="space-y-4">
          <h2 className="text-lg">Settings</h2>
          <SubjectSelect value={session ? session.subject_id ?? "" : subject} current={session?.subject_id} disabled={!!session} onChange={(e) => setSubject(e.target.value)} />
          <div className="grid grid-cols-3 items-end gap-3">{Object.keys(DEFAULTS).map((name) => <Input key={name} label={LABELS[name]} type="number" min={1} max={LIMITS[name]} defaultValue={settings[name]} disabled={!!session || !!pause} onChange={(e) => e.target.validity.valid && e.target.value && setSettings({ ...settings, [name]: Number(e.target.value) })} />)}</div>
          <p className="text-sm text-muted">Times are in minutes. In the Pomodoro method, every fourth break is a long one. Finished in this browser: {finished}.</p>
          {permission === "default" && <Button variant="secondary" className="w-full" onClick={async () => setPermission(await Notification.requestPermission())}><Bell aria-hidden className="size-4" />Notify me when time is up</Button>}
          {permission === "granted" && <p className="text-sm text-muted">Notifications are on while this page is open.</p>}
          {permission === "denied" && <p className="text-sm text-muted">Notifications are blocked in your browser settings.</p>}
        </Card>
      </div>
      <Card className="mt-6">
        <h2 className="mb-3 text-lg">Finished sessions</h2>
        {history.error ? <ErrorState error={history.error} onRetry={history.reload} /> : !history.data ? <LoadingBlock label="Loading sessions" /> : !history.data.total ? <p className="text-sm text-muted">No finished sessions yet.</p> : (
          <>
            <DataTable caption="Finished sessions" rows={history.data.items} columns={[
              { key: "started_at", label: "Started", render: (s) => formatMoment(s.started_at, zone) },
              { key: "subject", label: "Subject", render: (s) => subjectName(s.subject_id) ?? "None" },
              { key: "studied", label: "Studied", render: (s) => formatMinutes(Math.round(s.active_seconds / 60)) },
              { key: "planned", label: "Planned", render: (s) => formatMinutes(s.planned_minutes) },
            ]} />
            <Pagination data={history.data} onPage={setPage} />
          </>
        )}
      </Card>
      <ConfirmDialog open={resetting} onClose={() => setResetting(false)} title="Discard this session?" confirmLabel="Discard" onConfirm={() => { setResetting(false); change("discard"); }}>The time studied so far will not be saved.</ConfirmDialog>
    </>
  );
}
