import { Download, NotebookPen, Pin, Trash2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router";
import { Badge, Button, Card, ConfirmDialog, EmptyState, ErrorState, Input, LoadingBlock, PageHeader, SearchBar, Select, Tabs, Textarea } from "../../components/ui";
import Markdown from "../../components/Markdown";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useLoad, useSearch } from "../../lib/useAsync";
import { Pagination, saveBlob, SubjectSelect, useChange, useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";
import { splitTags } from "./KnowledgeLibrary";

const AUTOSAVE_MS = 1000;

/** Collects edits and saves them one request at a time, so that an older save can never overwrite a newer one. */
function useAutosave(id, onSaved) {
  const [state, setState] = useState("saved");
  const edits = useRef({});
  const timer = useRef(null);
  const running = useRef(null);
  const flush = useCallback(() => {
    clearTimeout(timer.current);
    running.current ??= (async () => {
      try {
        while (Object.keys(edits.current).length) {
          const batch = edits.current;
          edits.current = {};
          setState("saving");
          try {
            await api.saveNote(id, batch);
          } catch (error) {
            edits.current = { ...batch, ...edits.current };
            setState(error);
            throw error;
          }
        }
        setState("saved");
        onSaved();
      } finally {
        running.current = null;
      }
    })();
    return running.current;
  }, [id, onSaved]);
  const edit = (changes) => {
    edits.current = { ...edits.current, ...changes };
    setState("waiting");
    clearTimeout(timer.current);
    timer.current = setTimeout(() => flush().catch(() => {}), AUTOSAVE_MS);
  };
  const drop = () => { clearTimeout(timer.current); edits.current = {}; };

  useEffect(() => {
    const warn = (event) => { if (Object.keys(edits.current).length || running.current) event.preventDefault(); };
    window.addEventListener("beforeunload", warn);
    return () => {
      window.removeEventListener("beforeunload", warn);
      if (Object.keys(edits.current).length) flush().catch(() => {});
    };
  }, [flush]);
  return { state, edit, flush, drop };
}

function Editor({ note, onSaved, onDeleted }) {
  const change = useChange();
  const { subjects } = useWorkspace();
  const [fields, setFields] = useState({ ...note, tags: note.tags.join(", ") });
  const [removing, setRemoving] = useState(false);
  const { state, edit, flush, drop } = useAutosave(note.id, onSaved);
  const set = (name, value, saved = value) => {
    setFields((old) => ({ ...old, [name]: value }));
    if (name !== "title" || value.trim()) edit({ [name]: saved }); // A note keeps its last title while the field is empty.
  };
  const exportAs = (format) => change(async () => {
    await flush();
    saveBlob(await api.exportNote(note.id, format), `${fields.title.replace(/[\\/:*?"<>|]/g, " ").trim() || "note"}.${format}`);
  });
  const message = state === "saved" ? "Saved" : state === "saving" ? "Saving…" : state === "waiting" ? "Not saved yet" : null;
  const toggle = (name, Icon, label) => <Button variant="ghost" size="icon" aria-pressed={fields[name]} aria-label={label} onClick={() => set(name, !fields[name])}><Icon aria-hidden className={`size-4 ${fields[name] ? "fill-current text-primary" : ""}`} /></Button>;

  return (
    <Card as="section" aria-label="Note" className="space-y-4">
      <div className="flex flex-wrap items-center gap-1">
        <p role="status" className="mr-auto text-sm text-muted">{message}</p>
        {toggle("is_pinned", Pin, "Pin note")}
        <Button variant="ghost" size="sm" onClick={() => exportAs("md")}><Download aria-hidden className="size-4" />Markdown</Button>
        <Button variant="ghost" size="sm" onClick={() => exportAs("pdf")}><Download aria-hidden className="size-4" />PDF</Button>
        <Button variant="ghost" size="icon" aria-label="Delete note" onClick={() => setRemoving(true)}><Trash2 aria-hidden className="size-4" /></Button>
      </div>
      {!message && <ErrorState error={state} onRetry={() => flush().catch(() => {})} />}
      <Input label="Title" value={fields.title} maxLength={200} onChange={(e) => set("title", e.target.value)} error={fields.title.trim() ? undefined : "A note needs a title."} />
      <div className="grid gap-4 sm:grid-cols-2">
        <SubjectSelect value={fields.subject_id ?? ""} current={note.subject_id} onChange={(e) => set("subject_id", e.target.value || null)} />
        <Input label="Tags" value={fields.tags} hint="Separate tags with commas." onChange={(e) => set("tags", e.target.value, splitTags(e.target.value))} />
      </div>
      <Tabs label="Note view" tabs={[
        { id: "write", label: "Write", content: <Textarea label="Text" hint="You can use Markdown, such as # headings, **bold** and lists." value={fields.content} maxLength={100_000} rows={16} onChange={(e) => set("content", e.target.value)} /> },
        { id: "preview", label: "Preview", content: fields.content.trim() ? <Markdown>{fields.content}</Markdown> : <p className="text-sm text-muted">Nothing to show yet.</p> },
      ]} />
      {note.sources.length > 0 && <div className="border-t border-line pt-4 text-sm"><h3 className="mb-2">Sources</h3><ul className="space-y-1">{note.sources.map((s, i) => <li key={i}>{s.document_id ? <Link className="text-primary underline" to={`/student/knowledge-library?document=${s.document_id}`}>{s.filename}</Link> : s.filename}{s.page && `, page ${s.page}`}</li>)}</ul></div>}
      <ConfirmDialog open={removing} onClose={() => setRemoving(false)} title="Delete this note?" confirmLabel="Delete" onConfirm={async () => {
        drop();
        setRemoving(false);
        if (await change(() => api.deleteNote(note.id), "The note was deleted.")) { subjects.reload(); onDeleted(); }
      }}>{fields.title || note.title} will be removed. This cannot be undone.</ConfirmDialog>
    </Card>
  );
}

function OpenNote({ id, ...props }) {
  const note = useLoad(useCallback(() => api.note(id), [id]));
  if (note.error) return <ErrorState error={note.error} onRetry={note.reload} />;
  if (!note.data) return <Card><LoadingBlock label="Opening the note" rows={6} /></Card>;
  return <Editor note={note.data} {...props} />;
}

export default function Notes() {
  const { zone, subjects } = useWorkspace();
  const subjectName = useSubjectName();
  const change = useChange();
  const [params, setParams] = useSearchParams();
  const [filters, setFilters] = useState({ page: 1, page_size: 12 });
  const notes = useSearch(api.notes, filters);
  const open = params.get("note");
  const filter = (name) => (event) => setFilters((old) => ({ ...old, page: 1, [name]: event.target.value }));
  const create = () => change(async () => {
    const note = await api.createNote({ title: "Untitled note", subject_id: filters.subject_id || null });
    setParams({ note: note.id });
    notes.reload();
    subjects.reload();
  });
  const filtered = filters.q || filters.subject_id || filters.tag || filters.origin;
  return (
    <>
      <PageHeader title="Notes" description="Write your own notes, or keep replies from Ask AI. Changes are saved as you type." actions={<Button onClick={create}>New note</Button>} />
      <div className={`grid grid-cols-1 items-start gap-6 ${open ? "lg:grid-cols-[320px_minmax(0,1fr)]" : ""}`}>
        <Card className={open ? "max-lg:order-2" : ""}>
          <SearchBar label="Search notes" value={filters.q ?? ""} onChange={filter("q")} />
          <div className={`mt-4 mb-2 grid gap-3 ${open ? "" : "sm:grid-cols-3"}`}>
            <SubjectSelect empty="All subjects" value={filters.subject_id ?? ""} onChange={filter("subject_id")} />
            <Input label="Tag" value={filters.tag ?? ""} onChange={filter("tag")} placeholder="Any tag" />
            <Select label="Written by" value={filters.origin ?? ""} onChange={filter("origin")} options={[{ value: "", label: "Anyone" }, { value: "manual", label: "Me" }, { value: "ai", label: "AI" }]} />
          </div>
          {notes.error ? <ErrorState error={notes.error} onRetry={notes.reload} /> : !notes.data ? <LoadingBlock label="Loading notes" /> : !notes.data.total ? <EmptyState icon={NotebookPen} title={filtered ? "No matches" : "No notes yet"}>{filtered ? "Try another search or other filters." : "Start a note, or save a reply from the AI workspace."}</EmptyState> : (
            <>
              <ul className={`grid gap-3 ${open ? "" : "sm:grid-cols-2 xl:grid-cols-3"}`}>
                {notes.data.items.map((n) => (
                  <li key={n.id}>
                    <button type="button" aria-current={n.id === open || undefined} onClick={() => setParams({ note: n.id })} className={`h-full w-full rounded-lg border p-4 text-left transition-colors hover:border-primary ${n.id === open ? "border-primary bg-primary-soft" : "border-line"}`}>
                      <span className="flex items-start gap-2"><span className="min-w-0 flex-1 font-semibold wrap-anywhere">{n.title}</span>{n.is_pinned && <Pin aria-label="Pinned" className="size-4 shrink-0 text-primary" />}</span>
                      <span className="mt-1 line-clamp-2 text-sm text-muted wrap-anywhere">{n.content.replace(/[#*_`>|]/g, "").slice(0, 160) || "Empty"}</span>
                      <span className="mt-3 flex flex-wrap items-center gap-1.5 text-xs text-muted">{n.origin === "ai" && <Badge tone="accent">AI</Badge>}{subjectName(n.subject_id) && <Badge tone="primary">{subjectName(n.subject_id)}</Badge>}{n.tags.map((t) => <Badge key={t}>{t}</Badge>)}<span>{formatMoment(n.updated_at, zone, { dateStyle: "medium" })}</span></span>
                    </button>
                  </li>
                ))}
              </ul>
              <Pagination data={notes.data} onPage={(page) => setFilters({ ...filters, page })} />
            </>
          )}
        </Card>
        {open && <OpenNote key={open} id={open} onSaved={notes.reload} onDeleted={() => { setParams({}); notes.reload(); }} />}
      </div>
    </>
  );
}
