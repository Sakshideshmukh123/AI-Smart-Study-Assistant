import { Search } from "lucide-react";
import { useId } from "react";

const CONTROL =
  "w-full min-h-11 rounded-lg border border-line bg-surface px-3 py-2 text-base text-ink placeholder:text-muted sm:text-sm aria-invalid:border-danger disabled:opacity-60";

function Field({ label, hint, error, children }) {
  const id = useId();
  const note = error || hint;
  return (
    <div>
      <label htmlFor={id} className="mb-1.5 block text-sm font-medium">{label}</label>
      {children({ id, "aria-invalid": error ? true : undefined, "aria-describedby": note ? `${id}-note` : undefined })}
      {note && <p id={`${id}-note`} className={`mt-1.5 text-sm ${error ? "text-danger" : "text-muted"}`}>{note}</p>}
    </div>
  );
}

export const Input = ({ label, hint, error, ...props }) => (
  <Field {...{ label, hint, error }}>{(field) => <input {...field} {...props} className={CONTROL} />}</Field>
);

export const Textarea = ({ label, hint, error, rows = 4, ...props }) => (
  <Field {...{ label, hint, error }}>{(field) => <textarea {...field} rows={rows} {...props} className={CONTROL} />}</Field>
);

/** `options`: [{ value, label, disabled }] */
export const Select = ({ label, hint, error, options, ...props }) => (
  <Field {...{ label, hint, error }}>
    {(field) => (
      <select {...field} {...props} className={CONTROL}>
        {options.map((o) => <option key={o.value} value={o.value} disabled={o.disabled}>{o.label}</option>)}
      </select>
    )}
  </Field>
);

export function SearchBar({ label, className = "", ...props }) {
  return (
    <div className={`relative ${className}`}>
      <Search aria-hidden className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
      <input type="search" aria-label={label} placeholder={label} {...props} className={`${CONTROL} pl-9`} />
    </div>
  );
}
