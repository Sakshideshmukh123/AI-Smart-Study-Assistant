import { X } from "lucide-react";
import { useEffect, useId, useRef, useState } from "react";
import { Button } from "./Button";

/** Uses the browser's own dialog, which keeps focus inside and closes with Escape. */
export function Modal({ open, onClose, title, children, footer, side = false }) {
  const ref = useRef(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  const shape = side
    ? "m-0 h-dvh max-h-none w-80 max-w-[88vw] border-r"
    : "m-auto max-h-[85dvh] w-full max-w-lg rounded-2xl border max-sm:max-w-[calc(100vw-2rem)]";
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      onClose={onClose}
      onClick={(event) => event.target === ref.current && onClose()}
      className={`overflow-y-auto border-line bg-surface p-0 shadow-xl ${shape}`}
    >
      {open && (
        <div className="p-5">
          <div className="mb-4 flex items-center justify-between gap-4">
            <h2 id={titleId} className="text-lg">{title}</h2>
            <Button variant="ghost" size="icon" onClick={onClose} aria-label="Close" className="-m-2">
              <X aria-hidden className="size-5" />
            </Button>
          </div>
          {children}
          {footer && <div className="mt-6 flex flex-wrap justify-end gap-3">{footer}</div>}
        </div>
      )}
    </dialog>
  );
}

export function ConfirmDialog({ open, onClose, onConfirm, title, children, confirmLabel, loading }) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      title={title}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button variant="danger" onClick={onConfirm} loading={loading}>{confirmLabel}</Button>
        </>
      }
    >
      <div className="text-muted">{children}</div>
    </Modal>
  );
}

/** A button that opens a small panel. Closes on Escape, on an outside click, and when focus leaves. */
export function Dropdown({ label, trigger, children, className = "w-64" }) {
  const [open, setOpen] = useState(false);
  const root = useRef(null);
  const button = useRef(null);
  const panelId = useId();
  useEffect(() => {
    if (!open) return undefined;
    const outside = (event) => !root.current.contains(event.target) && setOpen(false);
    document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open]);

  return (
    <div
      ref={root}
      className="relative"
      onBlur={(event) => event.relatedTarget && !root.current.contains(event.relatedTarget) && setOpen(false)}
      onKeyDown={(event) => {
        if (event.key === "Escape" && open) {
          setOpen(false);
          button.current.focus();
        }
      }}
    >
      <button
        ref={button}
        type="button"
        aria-label={label}
        aria-expanded={open}
        aria-controls={open ? panelId : undefined}
        onClick={() => setOpen(!open)}
        className="flex min-h-11 min-w-11 items-center justify-center gap-2 rounded-lg px-2 text-muted transition-colors hover:bg-sunken hover:text-ink"
      >
        {trigger}
      </button>
      {open && (
        <div id={panelId} className={`absolute right-0 z-30 mt-2 max-w-[calc(100vw-2rem)] rounded-xl border border-line bg-surface p-2 shadow-lg ${className}`}>
          {typeof children === "function" ? children(() => setOpen(false)) : children}
        </div>
      )}
    </div>
  );
}

/** A short label shown on hover and keyboard focus. The child must already have an accessible name. */
export function Tooltip({ text, children }) {
  return (
    <span className="group/tip relative flex">
      {children}
      <span
        aria-hidden
        className="pointer-events-none absolute top-1/2 left-full z-40 ml-2 hidden -translate-y-1/2 rounded-md bg-slate-900 px-2 py-1 text-xs font-medium whitespace-nowrap text-white group-focus-within/tip:block group-hover/tip:block dark:bg-slate-100 dark:text-slate-900"
      >
        {text}
      </span>
    </span>
  );
}
