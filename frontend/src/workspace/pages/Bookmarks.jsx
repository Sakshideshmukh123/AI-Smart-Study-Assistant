import { Bookmark, Pencil, Trash2 } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, ConfirmDialog, EmptyState, ErrorState, LoadingBlock, PageHeader, SearchBar, Select, Textarea } from "../../components/ui";
import Markdown from "../../components/Markdown";
import { api } from "../../lib/api";
import { formatMoment } from "../../lib/dates";
import { useSearch } from "../../lib/useAsync";
import { FormDialog, Pagination, SubjectSelect, useChange, useSubjectName } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const TYPES = { question: "Question", mistake: "Mistake", explanation: "Explanation", concept: "Concept", note: "Note", document: "Document" };
function originalOf(b) {
  if (b.attempt_id) return `/student/assessment-history?attempt=${b.attempt_id}`;
  if (!b.resource_id) return null;
  return { note: `/student/notes?note=${b.resource_id}`, document: `/student/knowledge-library?document=${b.resource_id}` }[b.resource_type] ?? null;
}

export default function Bookmarks() {
  const { zone } = useWorkspace();
  const subjectName = useSubjectName();
  const change = useChange();
  const [filters, setFilters] = useState({ page: 1, page_size: 10 });
  const found = useSearch(api.bookmarks, filters);
  const [editing, setEditing] = useState(null);
  const [removing, setRemoving] = useState(null);
  const filter = (name) => (event) => setFilters((old) => ({ ...old, page: 1, [name]: event.target.value }));
  const filtered = filters.q || filters.resource_type || filters.subject_id;
  return (
    <>
      <PageHeader title="Bookmarks" description="Questions, mistakes, explanations, notes and documents you want to find again." />
      <Card>
        <div className="mb-5 grid items-end gap-4 sm:grid-cols-3">
          <SearchBar label="Search bookmarks" value={filters.q ?? ""} onChange={filter("q")} />
          <Select label="Type" value={filters.resource_type ?? ""} onChange={filter("resource_type")} options={[{ value: "", label: "All types" }, ...Object.entries(TYPES).map(([value, label]) => ({ value, label }))]} />
          <SubjectSelect empty="All subjects" value={filters.subject_id ?? ""} onChange={filter("subject_id")} />
        </div>
        {found.error ? <ErrorState error={found.error} onRetry={found.reload} /> : !found.data ? <LoadingBlock label="Loading bookmarks" /> : !found.data.total ? <EmptyState icon={Bookmark} title={filtered ? "No matches" : "No bookmarks yet"}>{filtered ? "Try another search or other filters." : "Use the bookmark buttons on quiz results, notes, documents and AI replies."}</EmptyState> : (
          <>
            <ul className="divide-y divide-line">
              {found.data.items.map((b) => (
                <li key={b.id} className="py-4 first:pt-0">
                  <div className="flex items-start gap-2">
                    <div className="min-w-0 flex-1">
                      <h2 className="text-base wrap-anywhere">{b.title}</h2>
                      <p className="mt-1 flex flex-wrap items-center gap-2 text-sm text-muted"><Badge tone={b.resource_type === "mistake" ? "danger" : "primary"}>{TYPES[b.resource_type]}</Badge>{subjectName(b.subject_id) && <Badge>{subjectName(b.subject_id)}</Badge>}{formatMoment(b.created_at, zone, { dateStyle: "medium" })}</p>
                      {b.content && <details className="mt-2 text-sm"><summary className="text-primary">Show text</summary><div className="mt-2"><Markdown>{b.content}</Markdown></div></details>}
                      {b.annotation && <p className="mt-2 rounded-lg bg-sunken p-3 text-sm whitespace-pre-wrap wrap-anywhere">{b.annotation}</p>}
                      {originalOf(b) && <Button to={originalOf(b)} variant="secondary" size="sm" className="mt-3" aria-label={`Open ${b.title}`}>Open original</Button>}
                    </div>
                    <Button variant="ghost" size="icon" aria-label={`Edit bookmark ${b.title}`} onClick={() => setEditing(b)}><Pencil aria-hidden className="size-4" /></Button>
                    <Button variant="ghost" size="icon" aria-label={`Remove bookmark ${b.title}`} onClick={() => setRemoving(b)}><Trash2 aria-hidden className="size-4" /></Button>
                  </div>
                </li>
              ))}
            </ul>
            <Pagination data={found.data} onPage={(page) => setFilters({ ...filters, page })} />
          </>
        )}
      </Card>
      <FormDialog open={!!editing} onClose={() => setEditing(null)} title="Edit bookmark" onSave={async (form) => { await api.saveBookmark(editing.id, { annotation: form.get("annotation"), subject_id: form.get("subject") || null }); found.reload(); }}>
        <Textarea label="Your comment" name="annotation" defaultValue={editing?.annotation} maxLength={2000} />
        <SubjectSelect name="subject" defaultValue={editing?.subject_id ?? ""} current={editing?.subject_id} />
      </FormDialog>
      <ConfirmDialog open={!!removing} onClose={() => setRemoving(null)} title="Remove this bookmark?" confirmLabel="Remove" onConfirm={async () => { const b = removing; setRemoving(null); if (await change(() => api.deleteBookmark(b.id), "Bookmark removed.")) found.reload(); }}>The original stays where it is. Your comment is deleted.</ConfirmDialog>
    </>
  );
}
