import { FileUp } from "lucide-react";
import { useId, useState } from "react";

/** Choose or drop files. `onFiles` receives an array. */
export function FileUpload({ label, hint, accept, disabled, onFiles }) {
  const id = useId();
  const [over, setOver] = useState(false);
  const send = (list) => list.length && !disabled && onFiles([...list]);
  return (
    <label
      htmlFor={id}
      onDragOver={(event) => { event.preventDefault(); setOver(true); }}
      onDragLeave={() => setOver(false)}
      onDrop={(event) => { event.preventDefault(); setOver(false); send(event.dataTransfer.files); }}
      className={`flex cursor-pointer flex-col items-center rounded-xl border-2 border-dashed px-4 py-6 text-center transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-primary ${over ? "border-primary bg-primary-soft" : "border-line hover:border-primary"} ${disabled ? "pointer-events-none opacity-60" : ""}`}
    >
      <FileUp aria-hidden className="mb-2 size-6 text-primary" />
      <span className="text-sm font-semibold">{label}</span>
      <span className="mt-1 text-sm text-muted">{hint}</span>
      <input id={id} type="file" multiple accept={accept} disabled={disabled} className="sr-only" onChange={(event) => { send(event.target.files); event.target.value = ""; }} />
    </label>
  );
}
