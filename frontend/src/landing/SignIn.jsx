import { useEffect, useState } from "react";
import { Navigate, useSearchParams } from "react-router";
import { BRAND } from "../brand";
import { Button, Card, ErrorState, Input, LoadingBlock } from "../components/ui";
import { homeOf, isPreview, useAuth } from "../context/AuthContext";
import { useAction } from "../lib/useAsync";

const TEXT = {
  signin: { title: "Sign in", button: "Sign in" },
  signup: { title: "Create your account", button: "Create account" },
  reset: { title: "Reset your password", button: "Send reset link" },
  recover: { title: "Choose a new password", button: "Save password" },
};
/** Only addresses inside this website, so a link cannot send people elsewhere after sign-in. */
const safePath = (path) => (path && /^\/(?![/\\])/.test(path) ? path : null);

export default function SignIn() {
  const auth = useAuth();
  const [params] = useSearchParams();
  const [chosen, setChosen] = useState("signin");
  const [notice, setNotice] = useState("");
  const [providers, setProviders] = useState([]);
  const form = auth.recovering ? "recover" : chosen;
  const { providers: loadProviders } = auth;
  useEffect(() => {
    loadProviders().then(setProviders, () => {}); // Without the list, email sign-in still works.
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once, when the page opens
  }, []);

  const submit = useAction(async (data) => {
    setNotice("");
    const [email, password] = [data.get("email")?.trim(), data.get("password")];
    if (form === "signin") await auth.signIn(email, password);
    if (form === "signup" && !(await auth.signUp(email, password, data.get("name").trim()))) setNotice("Check your inbox and confirm your email address. Then sign in.");
    if (form === "reset") {
      await auth.sendReset(email);
      setNotice("If this address has an account, a reset link is on its way. Open it in this browser.");
    }
    if (form === "recover") await auth.savePassword(password);
  });
  const provider = useAction(auth.signInWith);
  const change = (next) => { setChosen(next); setNotice(""); };

  if (auth.loading) return <div className="mx-auto max-w-md px-4 py-20"><LoadingBlock label="Checking your session" /></div>;
  if (auth.user && !isPreview(auth.user) && !auth.recovering) return <Navigate to={safePath(params.get("next")) ?? homeOf(auth.user)} replace />;
  const { title, button } = TEXT[form];
  const error = submit.error ?? provider.error ?? auth.error;

  return (
    <div className="mx-auto max-w-md px-4 py-14 sm:py-20">
      <title>{`${title} | ${BRAND.name}`}</title>
      <h1 className="mb-6 text-3xl">{title}</h1>
      <Card>
        {error && <div className="mb-5"><ErrorState error={error} onRetry={error === auth.error ? auth.retry : undefined} /></div>}
        {auth.signedIn && <Button variant="secondary" className="mb-5 w-full" onClick={auth.signOut}>Sign out</Button>}
        {notice && <p role="status" className="mb-5 rounded-xl bg-success-soft p-4 text-sm leading-6 text-success">{notice}</p>}
        <form className="space-y-4" onSubmit={(event) => { event.preventDefault(); submit.run(new FormData(event.currentTarget)); }}>
          {form === "signup" && <Input name="name" label="Full name" autoComplete="name" maxLength={120} required />}
          {form !== "recover" && <Input name="email" type="email" label="Email" autoComplete="email" required />}
          {form !== "reset" && <Input name="password" type="password" label={form === "recover" ? "New password" : "Password"} autoComplete={form === "signin" ? "current-password" : "new-password"} minLength={form === "signin" ? undefined : 8} hint={form === "signin" ? undefined : "At least 8 characters."} required />}
          <Button type="submit" className="w-full" loading={submit.loading}>{button}</Button>
        </form>
        {["signin", "signup"].includes(form) && providers.length > 0 && (
          <div className="mt-4 grid gap-3 border-t border-line pt-4">{providers.map(([id, name]) => <Button key={id} variant="secondary" loading={provider.loading} onClick={() => provider.run(id)}>Continue with {name}</Button>)}</div>
        )}
        {form !== "recover" && (
          <div className="mt-5 flex flex-wrap justify-between gap-2 text-sm">
            {form === "signin" ? <><Button variant="ghost" size="sm" onClick={() => change("signup")}>Create an account</Button><Button variant="ghost" size="sm" onClick={() => change("reset")}>Forgot password?</Button></> : <Button variant="ghost" size="sm" onClick={() => change("signin")}>Back to sign in</Button>}
          </div>
        )}
      </Card>
      {form === "signup" && <p className="mt-4 text-sm leading-6 text-muted">New accounts are student accounts. An administrator can change your role.</p>}
      {isPreview(auth.user) && <p className="mt-4 text-sm leading-6 text-muted">This computer also has the development preview on. <Button to="/start" variant="ghost" size="sm">Open the preview</Button></p>}
    </div>
  );
}
