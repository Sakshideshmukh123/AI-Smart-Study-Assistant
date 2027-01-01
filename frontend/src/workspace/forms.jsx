import { ChevronLeft, ChevronRight } from "lucide-react";
import { Button, ErrorState, Modal, Select } from "../components/ui";
import { useToast } from "../context/ToastContext";
import { useAction } from "../lib/useAsync";
import { useWorkspace } from "./WorkspaceContext";

export const PRIORITY = { high: { label: "High", tone: "danger" }, medium: { label: "Medium", tone: "warning" }, low: { label: "Low", tone: "neutral" } };
export const priorityOptions = Object.entries(PRIORITY).map(([value, { label }]) => ({ value, label }));

/** A form in a dialog. `onSave` gets the FormData. The dialog closes when it succeeds and shows the error when it fails. */
export function FormDialog({ open, title, onClose, onSave, saveLabel = "Save", children }) {
  return <Modal open={open} onClose={onClose} title={title}><DialogForm {...{ onClose, onSave, saveLabel }}>{children}</DialogForm></Modal>;
}

function DialogForm({ onClose, onSave, saveLabel, children }) {
  const save = useAction(async (form) => { await onSave(form); onClose(); });
  return (
    <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); save.run(new FormData(event.currentTarget)); }}>
      {children}
      {save.error && <ErrorState error={save.error} />}
      <div className="flex justify-end gap-3 pt-2"><Button variant="secondary" onClick={onClose}>Cancel</Button><Button type="submit" loading={save.loading}>{saveLabel}</Button></div>
    </form>
  );
}

/** Choose one of the student's subjects. Archived ones are hidden unless already chosen. */
export function SubjectSelect({ label = "Subject", empty = "No subject", current, ...props }) {
  const { subjects } = useWorkspace();
  const shown = (subjects.data ?? []).filter((s) => s.status === "active" || s.id === current);
  return <Select key={subjects.data ? "ready" : "loading"} label={label} options={[{ value: "", label: empty }, ...shown.map((s) => ({ value: s.id, label: s.name }))]} {...props} />;
}

export function useSubjectName() {
  const { subjects } = useWorkspace();
  return (id) => subjects.data?.find((s) => s.id === id)?.name;
}

/** Run a change, then report it. Returns true when it worked. */
export function useChange() {
  const toast = useToast();
  return async (call, message) => {
    try {
      await call();
      if (message) toast(message);
      return true;
    } catch (error) {
      toast(error.message, "error");
      return false;
    }
  };
}

/** `data` is a page from the API: { page, page_size, total }. */
export function Pagination({ data, onPage }) {
  const pages = Math.ceil(data.total / data.page_size);
  if (pages < 2) return null;
  return (
    <nav aria-label="Pages" className="mt-5 flex items-center justify-center gap-3 text-sm">
      <Button variant="secondary" size="icon" aria-label="Previous page" disabled={data.page <= 1} onClick={() => onPage(data.page - 1)}><ChevronLeft aria-hidden className="size-4" /></Button>
      <span>Page {data.page} of {pages}</span>
      <Button variant="secondary" size="icon" aria-label="Next page" disabled={data.page >= pages} onClick={() => onPage(data.page + 1)}><ChevronRight aria-hidden className="size-4" /></Button>
    </nav>
  );
}

export function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob);
  Object.assign(document.createElement("a"), { href: url, download: name }).click();
  setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
