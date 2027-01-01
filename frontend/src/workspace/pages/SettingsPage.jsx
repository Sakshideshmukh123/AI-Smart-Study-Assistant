import { useOutletContext } from "react-router";
import { Badge, Button, Card, ErrorState, Input, PageHeader, Select } from "../../components/ui";
import { isPreview, useAuth } from "../../context/AuthContext";
import { useTheme } from "../../context/ThemeContext";
import { useToast } from "../../context/ToastContext";
import { api } from "../../lib/api";
import { browserZone } from "../../lib/dates";
import { useAction } from "../../lib/useAsync";
import { useChange } from "../forms";
import { useWorkspace } from "../WorkspaceContext";

const FIELDS = [["full_name", "Full name", 120], ["institution", "Institution", 160], ["course", "Course", 160], ["study_year", "Year of study", 40]];
const zones = (...extra) => [...new Set([...(Intl.supportedValuesOf?.("timeZone") ?? []), "UTC", ...extra])].sort();

function Profile() {
  const { user, saveProfile } = useAuth();
  const toast = useToast();
  const save = useAction(async (form) => { await saveProfile(Object.fromEntries(form)); toast("Your profile was saved."); });
  if (isPreview(user)) return <p className="text-sm text-muted">The preview has no profile. Sign in to add your name, course and institution.</p>;
  return (
    <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); save.run(new FormData(event.currentTarget)); }}>
      <p className="text-sm text-muted wrap-anywhere">{user.email}, {user.role}</p>
      <div className="grid gap-4 sm:grid-cols-2">{FIELDS.map(([name, label, max]) => <Input key={name} name={name} label={label} defaultValue={user[name]} maxLength={max} required={name === "full_name"} />)}</div>
      {save.error && <ErrorState error={save.error} />}
      <Button type="submit" loading={save.loading}>Save profile</Button>
    </form>
  );
}

export default function SettingsPage() {
  const role = useOutletContext();
  const { user } = useAuth();
  const { theme, setTheme } = useTheme();
  const { status, preferences, zone } = useWorkspace();
  const change = useChange();
  const rows = [
    ["API", status.data ? ["success", "Connected"] : status.loading ? ["neutral", "Checking"] : ["danger", "Not reachable"]],
    ["Google Gemini", !status.data ? ["neutral", "Unknown"] : status.data.ai_configured ? ["success", "Connected"] : ["warning", "Not set up"]],
    ["Account", isPreview(user) ? ["warning", "Development preview"] : ["success", "Signed in"]],
  ];
  return (
    <>
      <PageHeader title="Settings" />
      <div className="grid max-w-3xl gap-6">
        <Card><h2 className="mb-4 text-lg">Profile</h2><Profile /></Card>
        <Card>
          <h2 className="mb-4 text-lg">Display</h2>
          <div className="grid gap-4 sm:grid-cols-2">
            <Select label="Theme" value={theme} onChange={(e) => setTheme(e.target.value)} options={[{ value: "light", label: "Light" }, { value: "dark", label: "Dark" }]} />
            {role === "student" && <Select label="Time zone" value={zone} onChange={async (e) => { if (await change(() => api.savePreferences({ timezone: e.target.value }), "Time zone saved.")) preferences.reload(); }} hint="Used for the dates you see." options={zones(zone, browserZone()).map((z) => ({ value: z, label: z.replaceAll("_", " ") }))} />}
          </div>
        </Card>
        <Card>
          <div className="mb-3 flex items-center justify-between"><h2 className="text-lg">Connections</h2><Button variant="secondary" size="sm" onClick={status.reload} loading={status.loading}>Check again</Button></div>
          <dl className="divide-y divide-line text-sm">{rows.map(([name, [tone, label]]) => <div key={name} className="flex items-center justify-between py-3"><dt>{name}</dt><dd><Badge tone={tone}>{label}</Badge></dd></div>)}</dl>
        </Card>
      </div>
    </>
  );
}
