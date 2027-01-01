import { BookOpenText, School } from "lucide-react";
import { Link } from "react-router";
import { BRAND, PREVIEW_ENABLED } from "../brand";
import { Badge, Button } from "../components/ui";

const Page = ({ title, children, wide }) => (
  <div className={`mx-auto min-h-[60vh] px-4 py-14 sm:px-6 sm:py-20 ${wide ? "max-w-4xl" : "max-w-2xl"}`}>
    <title>{`${title} | ${BRAND.name}`}</title>
    <h1 className="text-3xl">{title}</h1>
    {children}
  </div>
);
const Part = ({ title, children }) => <section className="mt-8"><h2 className="text-lg">{title}</h2><p className="mt-2 leading-7 text-muted">{children}</p></section>;
const Draft = () => <p className="mt-5 rounded-xl bg-warning-soft p-4 text-sm leading-6 text-warning">Draft for an early version. It describes how the software works today and needs a legal review before public launch.</p>;

const WORKSPACES = [
  { to: "/student", icon: BookOpenText, title: "Student workspace", text: "Documents, Study Agent, study plans and past paper analysis." },
  { to: "/faculty", icon: School, title: "Faculty workspace", text: "Course library and question paper drafts." },
];

export function Start() {
  return (
    <Page title="Choose a workspace" wide>
      <p className="mt-3 max-w-2xl leading-7 text-muted">Accounts are not connected to this website yet. You can open each workspace as a development preview.</p>
      <div className="mt-8 grid gap-4 sm:grid-cols-2">
        {WORKSPACES.map(({ to, icon: Icon, title, text }) => (
          <Link key={to} to={to} className="rounded-xl border border-line bg-surface p-6 transition-colors hover:border-primary">
            <div className="flex items-start justify-between"><Icon aria-hidden className="size-7 text-primary" /><Badge tone="warning">Development preview</Badge></div>
            <h2 className="mt-5 text-xl">{title}</h2>
            <p className="mt-2 leading-7 text-muted">{text}</p>
          </Link>
        ))}
      </div>
      <p className="mt-6 text-sm leading-6 text-muted">Both previews share the same local documents. Do not upload confidential files.</p>
    </Page>
  );
}

export const SignIn = () => (
  <Page title="Sign-in is coming next">
    <p className="mt-3 leading-7 text-muted">The original {BRAND.name} app already has email and Google accounts. This new website will use the same accounts in the next phase. Until then, you can open the workspace preview.</p>
    <Button to="/start" className="mt-7">Open the preview</Button>
  </Page>
);

export const PreviewClosed = () => (
  <Page title="The workspace is not open yet">
    <p className="mt-3 leading-7 text-muted">{PREVIEW_ENABLED ? "" : "This version of the website has the development preview turned off. The workspace will open when sign-in is ready."}</p>
    <Button to="/" className="mt-7">Back to home</Button>
  </Page>
);

export const NotFound = () => (
  <Page title="Page not found">
    <p className="mt-3 text-muted">The address may be wrong, or the page may have moved.</p>
    <Button to="/" className="mt-7">Back to home</Button>
  </Page>
);

export const Privacy = () => (
  <Page title="Privacy policy">
    <Draft />
    <Part title="What is stored">When you upload a PDF, the API saves its name, page count and text, linked to your account. In the development preview, everything belongs to one local preview account. The original PDF file is not kept.</Part>
    <Part title="What is sent to Google Gemini">When you use a feature that needs Gemini, your request is sent to Google together with text from your documents. Without a Gemini key, nothing is sent.</Part>
    <Part title="What stays in your browser">Your theme choice is saved in your browser. Conversations and feedback stay in the open page and disappear when you refresh it. This website uses no advertising or tracking cookies.</Part>
    <Part title="Deleting your data">Deleting a document removes its saved text from the database. Backups depend on who runs the installation.</Part>
  </Page>
);

export const Terms = () => (
  <Page title="Terms of service">
    <Draft />
    <Part title="Use of the service">{BRAND.name} is an early version for evaluation. Features can change, and it may not always be available.</Part>
    <Part title="AI output">Answers, plans and question papers can contain mistakes. Check them before you study from them, teach with them or use them in an exam.</Part>
    <Part title="Your documents">Upload only material you have the right to use. Do not upload confidential or personal information to the development preview.</Part>
  </Page>
);
