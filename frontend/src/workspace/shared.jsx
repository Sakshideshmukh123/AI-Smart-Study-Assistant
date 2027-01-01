import { Download, FileText, Trash2 } from "lucide-react";
import { useState } from "react";
import { Badge, Button, ConfirmDialog, DataTable, EmptyState, ErrorState, FileUpload, LoadingBlock, Select } from "../components/ui";
import { useToast } from "../context/ToastContext";
import { api } from "../lib/api";
import { CATEGORIES, useWorkspace } from "./WorkspaceContext";

export const categoryLabel = (value) => CATEGORIES.find((c) => c.value === value)?.label ?? value;

export function UploadPanel() {
  const { upload, uploading } = useWorkspace();
  const [category, setCategory] = useState("notes");
  return (
    <div className="space-y-4">
      <Select label="Document type" options={CATEGORIES} value={category} onChange={(e) => setCategory(e.target.value)} />
      <FileUpload label={uploading ? "Uploading…" : "Choose or drop PDFs"} hint="PDF with selectable text" accept="application/pdf,.pdf" disabled={uploading} onFiles={(files) => upload(files, category)} />
    </div>
  );
}

export function DocumentList({ limit, compact }) {
  const { documents } = useWorkspace();
  const toast = useToast();
  const [target, setTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);
  if (documents.error) return <ErrorState error={documents.error} onRetry={documents.reload} />;
  if (!documents.data) return <LoadingBlock label="Loading documents" />;
  if (!documents.data.length) return <EmptyState icon={FileText} title="No documents yet">Add a syllabus, notes or past papers to get started.</EmptyState>;

  const remove = async () => {
    setDeleting(true);
    try {
      await api.deleteDocument(target.id);
      toast(`${target.filename} was deleted.`);
    } catch (error) {
      toast(error.message, "error");
    }
    setDeleting(false);
    setTarget(null);
    documents.reload();
  };
  const removeButton = (row) => <Button variant="ghost" size="icon" aria-label={`Delete ${row.filename}`} onClick={() => setTarget(row)}><Trash2 aria-hidden className="size-4" /></Button>;
  const rows = documents.data.slice(0, limit);

  return (
    <>
      {compact ? (
        <ul className="divide-y divide-line">
          {rows.map((row) => <li key={row.id} className="flex items-center gap-3 py-1.5"><div className="min-w-0 flex-1 text-sm"><p className="truncate font-medium" title={row.filename}>{row.filename}</p><p className="text-muted">{categoryLabel(row.category)}</p></div>{removeButton(row)}</li>)}
        </ul>
      ) : (
        <DataTable
          caption="Your documents"
          rows={rows}
          columns={[
            { key: "filename", label: "Name", render: (row) => <span className="font-medium">{row.filename}</span> },
            { key: "category", label: "Type", render: (row) => <Badge>{categoryLabel(row.category)}</Badge> },
            { key: "pages", label: "Pages" },
            { key: "created_at", label: "Added", render: (row) => new Date(row.created_at).toLocaleDateString() },
            { key: "actions", label: "Actions", render: removeButton },
          ]}
        />
      )}
      <ConfirmDialog open={!!target} onClose={() => setTarget(null)} onConfirm={remove} loading={deleting} title="Delete this document?" confirmLabel="Delete">
        {target?.filename} and its saved text will be removed. This cannot be undone.
      </ConfirmDialog>
    </>
  );
}

export function Downloads({ files }) {
  if (!files?.length) return null;
  return (
    <div className="flex flex-wrap gap-2">
      {files.map((file) => <Button key={file.filename} href={`data:${file.media_type};base64,${file.data}`} download={file.filename} variant="secondary" size="sm"><Download aria-hidden className="size-4" />{file.filename}</Button>)}
    </div>
  );
}

/** Explains why a Gemini feature is off. Shows nothing while it is on or unknown. */
export function NeedsGemini({ children }) {
  const { status } = useWorkspace();
  if (status.data?.ai_configured !== false) return null;
  return <p className="mb-5 rounded-xl bg-warning-soft p-4 text-sm leading-6 text-warning">{children ?? "This feature needs Google Gemini."} Set GEMINI_API_KEY for the API and restart it to turn this on.</p>;
}
