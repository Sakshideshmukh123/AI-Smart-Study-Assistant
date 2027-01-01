import { CircleAlert, CircleCheck, X } from "lucide-react";
import { AnimatePresence, m } from "motion/react";
import { createContext, useCallback, useContext, useState } from "react";

const ToastContext = createContext(() => {});
/** Returns toast(message, tone), where tone is "success" or "error". */
export const useToast = () => useContext(ToastContext);

let nextId = 0;

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const dismiss = useCallback((id) => setToasts((all) => all.filter((t) => t.id !== id)), []);
  const toast = useCallback(
    (message, tone = "success") => {
      const id = ++nextId;
      setToasts((all) => [...all.slice(-2), { id, message, tone }]);
      setTimeout(() => dismiss(id), tone === "error" ? 9000 : 5000);
    },
    [dismiss],
  );

  return (
    <ToastContext value={toast}>
      {children}
      <div role="status" aria-live="polite" className="pointer-events-none fixed inset-x-4 bottom-4 z-50 flex flex-col items-end gap-2">
        <AnimatePresence>
          {toasts.map(({ id, message, tone }) => {
            const Icon = tone === "error" ? CircleAlert : CircleCheck;
            return (
              <m.div
                key={id}
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                className="pointer-events-auto flex w-full max-w-sm items-start gap-3 rounded-xl border border-line bg-surface p-4 text-sm shadow-lg"
              >
                <Icon aria-hidden className={`mt-0.5 size-5 shrink-0 ${tone === "error" ? "text-danger" : "text-success"}`} />
                <p className="flex-1 wrap-anywhere">{message}</p>
                <button type="button" onClick={() => dismiss(id)} aria-label="Dismiss" className="-m-1 rounded p-1 text-muted hover:text-ink">
                  <X aria-hidden className="size-4" />
                </button>
              </m.div>
            );
          })}
        </AnimatePresence>
      </div>
    </ToastContext>
  );
}
