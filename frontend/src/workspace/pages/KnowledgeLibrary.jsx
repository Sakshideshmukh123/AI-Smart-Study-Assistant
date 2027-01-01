import { Download, FileText, Pencil, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router";
import { Badge, Button, Card, ConfirmDialog, DataTable, EmptyState, ErrorState, FileUpload, Input, LoadingBlock, Modal, PageHeader, Progress, SearchBar, Select } from "../../components/ui";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useLoad, useSearch } from "../../lib/useAsync";
import { FormDialog, saveBlob, SubjectSelect, useChange, useSubjectName } from "../forms";
import { categoryLabel } from "../shared";
import { CATEGORIES, useWorkspace } from "../WorkspaceContext";

export const DOCUMENT_STATUS = { uploaded: ["neutral", "Uploaded"], processing: ["accent", "Processing"], ready: ["success", "Ready"], failed: ["danger", "Failed"] };
const size = (bytes) => (bytes === null ? "Unknown" : bytes < 1_000_000 ? `${Math.max(1, Math.round(bytes / 1000))} KB` : `${(bytes / 1_000_000).toFixed(1)} MB`);
const SORTS = [{ value: "newest", label: "Newest" }, { value: "recent", label: "Recently opened" }, { value: "name", label: "Name" }, { value: "size", label: "Size" }];
export const splitTags = (text) => text.split(",").map((t) => t.trim()).filter(Boolean);

function Upload({ onDone }) {
  const [category, setCategory] = useState("notes");
  const [params] = useSearchParams();
  const [subject, setSubject] = useState(params.get("subject") ?? "");
  const [queue, setQueue] = useState([]);
  const busy = queue.some((q) => !q.done && !q.error);
  const send = async (files) => {
    const items = files.map((file) => ({ id: crypto.randomUUID(), name: file.name, file, percent: 0 }));
    const update = (id, next) => setQueue((all) => all.map((q) => (q.id === id ? { ...q, ...next } : q)));
    setQueue(items);
    for (const { id, file } of items) {
      try {
        await api.addDocument(file, { category, subject_id: subject }, (percent) => update(id, { percent }));
        update(id, { done: true, percent: 100 });
        onDone();
      } catch (error) {
        update(id, { error });
      }
    }
  };
  return (
    <Card className="space-y-4">
      <h2 className="text-lg">Add documents</h2>
      <Select label="Document type" value={category} onChange={(e) => setCategory(e.target.value)} options={CATEGORIES} />
      <SubjectSelect value={subject} onChange={(e) => setSubject(e.target.value)} />
      <FileUpload label={busy ? "Uploading…" : "Choose or drop files"} hint="PDF, DOCX or TXT with selectable text" accept=".pdf,.docx,.txt" disabled={busy} onFiles={send} />
      {queue.length > 0 && <ul aria-label="Uploads" className="space-y-3">{queue.map((q) => <li key={q.id} className="text-sm wrap-anywhere">{q.error ? <p role="alert" className="text-danger">{q.name}: {q.error.message}</p> : <Progress label={q.done ? `${q.name} was uploaded` : q.name} value={q.percent} />}</li>)}</ul>}
    </Card>
  );
}

function Preview({ id, onClose }) {
  const document = useLoad(useCallback(() => api.readDocument(id), [id]));
  const d = document.data;
  const LIMIT = 30_000;
  return (
    <Modal open onClose={onClose} title={d?.filename ?? "Document"} footer={d?.status === "ready" && <Button to={`/student/ai-workspace?document=${id}`}>Ask about it</Button>}>
      {document.error && <ErrorState error={document.error} onRetry={document.reload} />}
      {!d && !document.error && <LoadingBlock label="Opening the document" />}
      {d && (d.text ? <><p className="mb-3 text-sm text-muted">The text that was read from this file{d.text.length > LIMIT ? ". Only the beginning is shown" : ""}.</p><div tabIndex={0} role="region" aria-label="Document text" className="max-h-[55dvh] overflow-y-auto rounded-lg bg-sunken p-4 text-sm leading-6 whitespace-pre-wrap wrap-anywhere">{d.text.slice(0, LIMIT)}</div></> : <p className="text-sm text-muted">{d.processing_error ?? "This document has not been read yet."}</p>)}
    </Modal>
  );
}

export default function KnowledgeLibrary() {
  const { documents, zone } = useWorkspace();
  const subjectName = useSubjectName();
  const change = useChange();
  const [params, setParams] = useSearchParams();
  const [filters, setFilters] = useState({ sort: "newest" });
  const found = useSearch(api.findDocuments, filters);
  const [editing, setEditing] = useState(null);
  const [removing, setRemoving] = useState(null);
  const filter = (name) => (event) => setFilters((old) => ({ ...old, [name]: event.target.value }));
  const all = documents.data ?? [];

  // The shared list is refreshed while files are being read. Follow it.
  const { reload } = found;
  const stamp = all.map((d) => d.id + d.status).join();
  useEffect(() => { reload(); }, [stamp, reload]);
  const refresh = () => { documents.reload(); reload(); };
  const apply = async (call, message) => { if (await change(call, message)) refresh(); };
  const filtered = Object.entries(filters).some(([name, value]) => name !== "sort" && value);

  const actions = (d) => (
    <span className="-mx-2 flex justify-end max-sm:flex-wrap">
      {d.status === "failed" && d.has_original && <Button variant="secondary" size="sm" aria-label={`Try to read ${d.filename} again`} onClick={() => apply(() => api.processDocument(d.id))}>Try again</Button>}
      {d.has_original && <Button variant="ghost" size="icon" aria-label={`Download ${d.filename}`} onClick={() => change(async () => saveBlob(await api.documentFile(d.id), d.filename))}><Download aria-hidden className="size-4" /></Button>}
      <Button variant="ghost" size="icon" aria-label={`Edit ${d.filename}`} onClick={() => setEditing(d)}><Pencil aria-hidden className="size-4" /></Button>
      <Button variant="ghost" size="icon" aria-label={`Delete ${d.filename}`} onClick={() => setRemoving(d)}><Trash2 aria-hidden className="size-4" /></Button>
    </span>
  );

  return (
    <>
      <PageHeader title="Study Material" description="Your notes, past papers and syllabus. Quizzes and answers use only these files." />
      <div className="grid grid-cols-1 items-start gap-6 xl:grid-cols-[minmax(0,1fr)_300px]">
        <Card className="max-xl:order-2">
          <SearchBar label="Search names and text" value={filters.q ?? ""} onChange={filter("q")} />
          <div className="mt-4 mb-4 grid grid-cols-2 gap-3 md:grid-cols-3">
            <SubjectSelect empty="All subjects" value={filters.subject_id ?? ""} onChange={filter("subject_id")} />
            <Select label="Type" value={filters.category ?? ""} onChange={filter("category")} options={[{ value: "", label: "All types" }, ...CATEGORIES]} />
            <Select label="Sort by" value={filters.sort} onChange={filter("sort")} options={SORTS} />
          </div>
          {found.error ? <ErrorState error={found.error} onRetry={reload} /> : !found.data ? <LoadingBlock label="Loading documents" /> : !found.data.length ? <EmptyState icon={FileText} title={filtered ? "No matches" : "No documents yet"}>{filtered ? "Try another search or other filters." : "Add a syllabus, notes or past papers to get started."}</EmptyState> : (
            <DataTable caption="Your documents" rows={found.data} columns={[
              { key: "filename", label: "Name", render: (d) => <span><button type="button" className="text-left font-medium text-primary hover:underline" onClick={() => setParams({ document: d.id })}>{d.filename}</button><span className="mt-0.5 block text-muted">{[categoryLabel(d.category), subjectName(d.subject_id)].filter(Boolean).join(" · ")}</span>{d.processing_error && <span className="mt-1 block text-danger">{d.processing_error}</span>}</span> },
              { key: "status", label: "Status", render: (d) => <Badge tone={DOCUMENT_STATUS[d.status][0]}>{DOCUMENT_STATUS[d.status][1]}</Badge> },
              { key: "created_at", label: "Added", render: (d) => <span className="whitespace-nowrap">{formatMoment(d.created_at, zone, { dateStyle: "medium" })}<span className="block text-muted">{size(d.file_size)}</span></span> },
              { key: "actions", label: "Actions", render: actions },
            ]} />
          )}
        </Card>
        <Upload onDone={refresh} />
      </div>
      {params.get("document") && <Preview id={params.get("document")} onClose={() => setParams({}, { replace: true })} />}
      <FormDialog open={!!editing} onClose={() => setEditing(null)} title="Edit document" onSave={async (form) => {
        await api.saveDocument(editing.id, { filename: form.get("filename"), category: form.get("category"), subject_id: form.get("subject") || null });
        refresh();
      }}>
        <Input label="Name" name="filename" defaultValue={editing?.filename} maxLength={250} required />
        <Select label="Type" name="category" defaultValue={editing?.category} options={CATEGORIES} />
        <SubjectSelect name="subject" defaultValue={editing?.subject_id ?? ""} current={editing?.subject_id} />
      </FormDialog>
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} title="Delete this document?" confirmLabel="Delete" onConfirm={async () => { const d = removing; setRemoving(null); await apply(() => api.deleteDocument(d.id), `${d.filename} was deleted.`); }}>
        {removing?.filename}, its original file and its saved text will be removed. Notes and quizzes made from it stay. This cannot be undone.
      </ConfirmDialog>
    </>
  );
}
