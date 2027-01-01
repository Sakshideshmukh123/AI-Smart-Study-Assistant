import { Badge, Button, Card, PageHeader, Select } from "../../components/ui";
import { useTheme } from "../../context/ThemeContext";
import { useWorkspace } from "../WorkspaceContext";

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { status } = useWorkspace();
  const rows = [
    ["API", status.data ? ["success", "Connected"] : status.loading ? ["neutral", "Checking"] : ["danger", "Not reachable"]],
    ["Google Gemini", !status.data ? ["neutral", "Unknown"] : status.data.ai_configured ? ["success", "Connected"] : ["warning", "Not set up"]],
    ["Sign-in", ["neutral", "Planned for the next phase"]],
  ];
  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid max-w-3xl gap-6">
        <Card><h2 className="mb-4 text-lg">Appearance</h2><div className="max-w-xs"><Select label="Theme" value={theme} onChange={(e) => setTheme(e.target.value)} options={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }]} /></div></Card>
        <Card>
          <div className="mb-3 flex items-center justify-between"><h2 className="text-lg">Connections</h2><Button variant="secondary" size="sm" onClick={status.reload} loading={status.loading}>Check again</Button></div>
          <dl className="divide-y divide-line text-sm">{rows.map(([name, [tone, label]]) => <div key={name} className="flex items-center justify-between py-3"><dt>{name}</dt><dd><Badge tone={tone}>{label}</Badge></dd></div>)}</dl>
        </Card>
      </div>
    </>
  );
}
