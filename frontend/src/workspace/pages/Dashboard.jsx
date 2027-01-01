import { ArrowRight } from "lucide-react";
import { Link, useOutletContext } from "react-router";
import { Badge, Card, ErrorState, PageHeader, Progress, Skeleton } from "../../components/ui";
import { itemUrl, ROLES } from "../nav";
import { DocumentList } from "../shared";
import { CATEGORIES, useWorkspace } from "../WorkspaceContext";

const HINTS = {
  evidence: "See what to study next, and why", coverage: "Find topics your papers never test",
  knowledge: "Give the Study Agent a goal", roadmap: "Plan your time until the exam", revision: "Find questions that come up again",
  library: "Add and organise course files", "question-papers": "Draft a balanced paper",
};

export default function Dashboard() {
  const role = useOutletContext();
  const { status, documents } = useWorkspace();
  const count = (category) => documents.data?.filter((d) => d.category === category).length;
  const ready = documents.data && Math.round((CATEGORIES.filter((c) => count(c.value)).length / CATEGORIES.length) * 100);
  const tools = ROLES[role].items.filter((i) => HINTS[i.path]);
  const columns = tools.length === 3 ? "md:grid-cols-3" : "sm:grid-cols-2 xl:grid-cols-4";

  return (
    <>
      <PageHeader title={role === "student" ? "Your study space" : "Your teaching space"} description="Everything here comes from your own documents. Progress charts will appear once there are real results to show." />
      {status.error && <div className="mb-6"><ErrorState error={status.error} onRetry={() => { status.reload(); documents.reload(); }} /></div>}
      <div className={`grid gap-4 ${columns}`}>
        {tools.map((item) => (
          <Link key={item.path} to={itemUrl(role, item)} className="group flex items-start gap-4 rounded-xl border border-line bg-surface p-5 transition-colors hover:border-primary">
            <item.icon aria-hidden className="mt-0.5 size-5 shrink-0 text-primary" />
            <span className="flex-1"><span className="block font-display font-semibold">{item.label}</span><span className="mt-1 block text-sm text-muted">{HINTS[item.path]}</span></span>
            <ArrowRight aria-hidden className="size-4 text-muted transition-transform group-hover:translate-x-0.5" />
          </Link>
        ))}
      </div>
      <div className="mt-6 grid grid-cols-1 items-start gap-6 lg:grid-cols-[2fr_1fr]">
        <Card><h2 className="mb-3 text-lg">Recent documents</h2><DocumentList limit={5} /></Card>
        <Card>
          <h2 className="mb-4 text-lg">Library</h2>
          <dl className="mb-5 space-y-3 text-sm">
            {CATEGORIES.map((c) => <div key={c.value} className="flex justify-between"><dt className="text-muted">{c.label}</dt><dd className="font-semibold">{documents.data ? count(c.value) : documents.loading ? <Skeleton className="h-4 w-6" /> : "Unknown"}</dd></div>)}
            <div className="flex justify-between"><dt className="text-muted">Gemini</dt><dd>{status.data ? <Badge tone={status.data.ai_configured ? "success" : "warning"}>{status.data.ai_configured ? "Connected" : "Not set up"}</Badge> : "Unknown"}</dd></div>
          </dl>
          {documents.data && <Progress label="Document types added" value={ready} />}
        </Card>
      </div>
    </>
  );
}
