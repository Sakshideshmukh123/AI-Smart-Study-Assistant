import { Lightbulb } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router";
import { Badge, Button, Card, ErrorState, LoadingBlock } from "../components/ui";
import { api } from "../lib/api";
import { useLoad } from "../lib/useAsync";
import { PRIORITY, useChange } from "./forms";

/** What to do next. The reasons and the evidence come from the API. */
export default function Recommendations() {
  const list = useLoad(api.recommendations);
  const change = useChange();
  const navigate = useNavigate();
  const [all, setAll] = useState(false);
  const set = async (item, status, message) => { if (await change(() => api.setRecommendation(item.id, status), message)) list.reload(); };
  const open = async (item) => {
    if (item.status === "active") await change(() => api.setRecommendation(item.id, "accepted"));
    navigate(item.action_url);
  };
  return (
    <Card as="section" aria-labelledby="next-step">
      <div className="mb-4 flex flex-wrap items-center gap-2"><Lightbulb aria-hidden className="size-5 text-primary" /><h2 id="next-step" className="text-lg">Recommended next</h2><Badge>Rule-based, not AI</Badge></div>
      {list.error ? <ErrorState error={list.error} onRetry={list.reload} /> : !list.data ? <LoadingBlock label="Loading recommendations" rows={2} /> : !list.data.length ? <p className="text-sm text-muted">Nothing to suggest right now. Suggestions appear as you add documents and take quizzes.</p> : (
        <ul className="divide-y divide-line">
          {list.data.slice(0, all ? undefined : 1).map((r) => (
            <li key={r.id} className="py-4 first:pt-0 last:pb-0">
              <div className="flex flex-wrap items-center gap-2"><h3 className="wrap-anywhere">{r.title}</h3><Badge tone={PRIORITY[r.priority].tone}>{PRIORITY[r.priority].label}</Badge>{r.status === "accepted" && <Badge tone="accent">Accepted</Badge>}</div>
              <p className="mt-1 text-sm">{r.reason}</p>
              <p className="mt-1 text-sm text-muted">{r.evidence}</p>
              <div className="mt-3 flex flex-wrap gap-2"><Button size="sm" onClick={() => open(r)}>{r.action_label}</Button><Button size="sm" variant="secondary" aria-label={`Mark “${r.title}” as done`} onClick={() => set(r, "completed", "Marked as done.")}>Done</Button><Button size="sm" variant="ghost" aria-label={`Dismiss “${r.title}”`} onClick={() => set(r, "dismissed", "Dismissed. It will not return for a week.")}>Dismiss</Button></div>
            </li>
          ))}
        </ul>
      )}
      {list.data?.length > 1 && <Button variant="ghost" size="sm" className="mt-3 -ml-3" aria-expanded={all} onClick={() => setAll(!all)}>{all ? "Show only the first" : `Show ${list.data.length - 1} more`}</Button>}
    </Card>
  );
}
