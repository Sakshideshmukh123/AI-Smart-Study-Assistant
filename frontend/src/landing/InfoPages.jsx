import { Navigate } from "react-router";
import { BRAND } from "../brand";
import { Button, LoadingBlock } from "../components/ui";
import { homeOf, isPreview, useAuth } from "../context/AuthContext";

const Page = ({ title, children }) => (
  <div className="mx-auto min-h-[60vh] max-w-2xl px-4 py-14 sm:px-6 sm:py-20">
    <title>{`${title} | ${BRAND.name}`}</title>
    <h1 className="text-3xl">{title}</h1>
    {children}
  </div>
);
const Part = ({ title, children }) => <section className="mt-8"><h2 className="text-lg">{title}</h2><p className="mt-2 leading-7 text-muted">{children}</p></section>;
const Draft = () => <p className="mt-5 rounded-xl bg-warning-soft p-4 text-sm leading-6 text-warning">Draft for an early version. It describes how the software works today and needs a legal review before public launch.</p>;

/** Sends each person to their own workspace. The development preview opens the student one. */
export function Start() {
  const { loading, user } = useAuth();
  if (loading) return <Page title="Opening your workspace"><div className="mt-8"><LoadingBlock /></div></Page>;
  if (!user) return <Navigate to="/sign-in" replace />;
  return <Navigate to={isPreview(user) ? "/student" : homeOf(user)} replace />;
}

export const NotFound = () => (
  <Page title="Page not found">
    <p className="mt-3 text-muted">The address may be wrong, or the page may have moved.</p>
    <Button to="/" className="mt-7">Back to home</Button>
  </Page>
);

export const Privacy = () => (
  <Page title="Privacy policy">
    <Draft />
    <Part title="What is stored">When you upload a document, the API saves the original file and its text, linked to your account. It also saves the subjects, notes, quiz answers and placement rounds you create, the text of your resume, the lectures you marked as watched, and a list of what you did and when. In the development preview, everything belongs to one local preview account.</Part>
    <Part title="What is sent to Google Gemini">When you use a feature that needs Gemini, your request is sent to Google together with text from your documents. Mock interviews send the text of your resume and your answers. Without a Gemini key, nothing is sent.</Part>
    <Part title="YouTube and speech">Lectures play from YouTube, which is contacted only when you press play. If you speak an answer, your browser's own speech service turns it into text, and that service may send the sound to the browser's maker.</Part>
    <Part title="What stays in your browser">Your sign-in and your theme are saved in your browser. Replies you do not save as a note disappear when you refresh the page. This website uses no advertising or tracking cookies.</Part>
    <Part title="Deleting your data">Deleting a document removes the original file and its saved text. Quizzes and notes you already made from it stay, and can contain sentences from it. Backups depend on who runs the installation.</Part>
  </Page>
);

export const Terms = () => (
  <Page title="Terms of service">
    <Draft />
    <Part title="Use of the service">{BRAND.name} is an early version for evaluation. Features can change, and it may not always be available.</Part>
    <Part title="AI output">Answers, notes and quizzes can contain mistakes. Check them before you study from them.</Part>
    <Part title="Your documents">Upload only material you have the right to use. Do not upload confidential or personal information to the development preview.</Part>
  </Page>
);
