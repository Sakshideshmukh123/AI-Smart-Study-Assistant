import { ChevronDown, CircleAlert } from "lucide-react";
import { useId, useRef, useState } from "react";
import { Button } from "./Button";

export const Card = ({ as: Tag = "div", className = "", ...props }) => (
  <Tag className={`rounded-xl border border-line bg-surface p-5 shadow-xs ${className}`} {...props} />
);

const TONES = {
  neutral: "bg-sunken text-muted",
  primary: "bg-primary-soft text-primary",
  success: "bg-success-soft text-success",
  warning: "bg-warning-soft text-warning",
  danger: "bg-danger-soft text-danger",
  accent: "bg-accent-soft text-accent",
};
export const Badge = ({ tone = "neutral", className = "", children }) => (
  <span className={`inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-xs font-semibold whitespace-nowrap ${TONES[tone]} ${className}`}>{children}</span>
);

const STATUS = { available: ["success", "Available"], partial: ["accent", "Partly available"], planned: ["neutral", "Planned"] };
/** Shows whether a feature really works today. */
export const StatusBadge = ({ status }) => <Badge tone={STATUS[status][0]}>{STATUS[status][1]}</Badge>;

export const Avatar = ({ name }) => (
  <span aria-hidden className="flex size-8 shrink-0 items-center justify-center rounded-full bg-primary-soft text-xs font-bold text-primary">
    {name.split(" ").map((part) => part[0]).slice(0, 2).join("").toUpperCase()}
  </span>
);

export function Progress({ label, value }) {
  return (
    <div>
      <div className="mb-1.5 flex justify-between text-sm"><span>{label}</span><span className="text-muted">{value}%</span></div>
      <div role="progressbar" aria-label={label} aria-valuenow={value} aria-valuemin={0} aria-valuemax={100} className="h-2 overflow-hidden rounded-full bg-sunken">
        <div className="h-full rounded-full bg-brand transition-[width]" style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}

export const Skeleton = ({ className = "h-4 w-full" }) => <div aria-hidden className={`animate-pulse rounded-md bg-sunken ${className}`} />;

export const LoadingBlock = ({ label = "Loading", rows = 3 }) => (
  <div role="status" className="space-y-3">
    <span className="sr-only">{label}</span>
    {Array.from({ length: rows }, (_, i) => <Skeleton key={i} className="h-11 w-full" />)}
  </div>
);

export function EmptyState({ icon: Icon, title, children, action }) {
  return (
    <div className="flex flex-col items-center px-4 py-10 text-center">
      {Icon && <span className="mb-4 rounded-xl bg-primary-soft p-3 text-primary"><Icon aria-hidden className="size-6" /></span>}
      <p className="font-display font-semibold">{title}</p>
      <div className="mt-1.5 max-w-md text-sm text-muted">{children}</div>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({ error, onRetry }) {
  return (
    <div role="alert" className="flex flex-wrap items-center gap-3 rounded-xl bg-danger-soft p-4 text-sm text-danger">
      <CircleAlert aria-hidden className="size-5 shrink-0" />
      <p className="min-w-48 flex-1 wrap-anywhere">{error.message}</p>
      {onRetry && <Button variant="secondary" size="sm" onClick={onRetry}>Try again</Button>}
    </div>
  );
}

export function PageHeader({ title, description, actions }) {
  return (
    <header className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div className="max-w-2xl">
        <h1 className="text-2xl sm:text-3xl">{title}</h1>
        {description && <p className="mt-2 text-muted">{description}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-3">{actions}</div>}
    </header>
  );
}

/** `columns`: [{ key, label, render }]. Rows become stacked cards on small screens. */
export function DataTable({ caption, columns, rows, rowKey = "id" }) {
  return (
    <table className="w-full text-left text-sm">
      <caption className="sr-only">{caption}</caption>
      <thead className="border-b border-line text-muted max-sm:sr-only">
        <tr>{columns.map((c) => <th key={c.key} scope="col" className="px-3 py-3 font-medium">{c.label}</th>)}</tr>
      </thead>
      <tbody className="divide-y divide-line">
        {rows.map((row) => (
          <tr key={row[rowKey]} className="max-sm:block max-sm:py-3">
            {columns.map((c) => (
              <td key={c.key} className="px-3 py-3 max-sm:flex max-sm:items-center max-sm:justify-between max-sm:gap-4 max-sm:py-1.5">
                <span aria-hidden className="shrink-0 text-muted sm:hidden">{c.label}</span>
                <span className="wrap-anywhere max-sm:text-right">{c.render ? c.render(row) : row[c.key]}</span>
              </td>
            ))}
          </tr>
        ))}
      </tbody>
    </table>
  );
}

/** `tabs`: [{ id, label, content }] */
export function Tabs({ label, tabs }) {
  const [active, setActive] = useState(tabs[0].id);
  const base = useId();
  const list = useRef(null);
  const move = (event) => {
    const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
    if (!step) return;
    event.preventDefault();
    const index = (tabs.findIndex((t) => t.id === active) + step + tabs.length) % tabs.length;
    setActive(tabs[index].id);
    list.current.children[index].focus();
  };
  return (
    <div>
      <div ref={list} role="tablist" aria-label={label} onKeyDown={move} className="flex border-b border-line">
        {tabs.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            id={`${base}-${t.id}`}
            aria-selected={t.id === active}
            aria-controls={`${base}-panel`}
            tabIndex={t.id === active ? 0 : -1}
            onClick={() => setActive(t.id)}
            className={`-mb-px min-h-11 flex-1 border-b-2 px-3 text-sm font-medium ${t.id === active ? "border-primary text-primary" : "border-transparent text-muted hover:text-ink"}`}
          >
            {t.label}
          </button>
        ))}
      </div>
      <div role="tabpanel" id={`${base}-panel`} aria-labelledby={`${base}-${active}`} tabIndex={0} className="pt-4">
        {tabs.find((t) => t.id === active).content}
      </div>
    </div>
  );
}

/** `items`: [{ question, answer }] */
export function Accordion({ items }) {
  return (
    <div className="divide-y divide-line border-y border-line">
      {items.map(({ question, answer }) => (
        <details key={question} className="group">
          <summary className="flex min-h-14 list-none items-center justify-between gap-4 py-4 font-display font-semibold [&::-webkit-details-marker]:hidden">
            {question}
            <ChevronDown aria-hidden className="size-5 shrink-0 text-muted transition-transform group-open:rotate-180" />
          </summary>
          <p className="max-w-3xl pb-5 leading-7 text-muted">{answer}</p>
        </details>
      ))}
    </div>
  );
}
