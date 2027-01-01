import { Navigate, useLocation } from "react-router";
import { Button, EmptyState, ErrorState, LoadingBlock } from "../components/ui";
import { homeOf, isPreview, useAuth } from "../context/AuthContext";

/** Opens a workspace only for the right role. The API checks the role again on every request. */
export default function Gate({ role, children }) {
  const { loading, user, error, retry, signedIn, signOut } = useAuth();
  const { pathname, search } = useLocation();
  const frame = (content) => <main className="mx-auto max-w-xl px-4 py-20">{content}</main>;
  if (loading) return frame(<LoadingBlock label="Checking your session" />);
  if (error) return frame(<><ErrorState error={error} onRetry={retry} />{signedIn && <Button variant="secondary" className="mt-4" onClick={signOut}>Sign out</Button>}</>);
  if (!user) return <Navigate to={`/sign-in?next=${encodeURIComponent(pathname + search)}`} replace />;
  if (!isPreview(user) && homeOf(user) !== `/${role}`)
    return frame(<EmptyState title="This workspace is for another role" action={<Button to={homeOf(user)}>Open your workspace</Button>}>You are signed in with the role {user.role}.</EmptyState>);
  return children;
}
