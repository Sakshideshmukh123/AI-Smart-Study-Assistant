import { useOutletContext } from "react-router";
import { Button, Card, PageHeader, StatusBadge } from "../../components/ui";

/** An honest placeholder for a feature that is not built yet. */
export default function PlannedPage({ item }) {
  const role = useOutletContext();
  return (
    <>
      <PageHeader title={item.label} description={item.text} />
      <Card className="max-w-2xl">
        <div className="flex flex-wrap items-center gap-3"><item.icon aria-hidden className="size-6 text-primary" /><StatusBadge status="planned" /><span className="text-sm text-muted">{item.phase ? `Planned for phase ${item.phase}` : "No date or phase yet"}</span></div>
        <h2 className="mt-6 text-base">What it will do</h2>
        <ul className="mt-2 list-disc space-y-1.5 pl-5 leading-7 text-muted">{item.points.map((p) => <li key={p}>{p}</li>)}</ul>
        <Button to={`/${role}`} variant="secondary" className="mt-6">Back to dashboard</Button>
      </Card>
    </>
  );
}
