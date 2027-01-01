import { createContext, useCallback, useContext, useEffect, useRef, useState } from "react";
import { Outlet } from "react-router";
import { api, setTokenSource } from "../lib/api";

const AuthContext = createContext(null);
export const useAuth = () => useContext(AuthContext);

export const isPreview = (user) => user?.role === "Preview";
/** The workspace that belongs to a role. */
export const homeOf = (user) => (["Student", "Preview"].includes(user.role) ? "/student" : "/faculty");

const MESSAGES = {
  invalid_credentials: "Incorrect email or password.",
  email_not_confirmed: "Confirm your email address first. Check your inbox for the link.",
  user_already_exists: "An account with this email already exists. Sign in instead.",
  email_exists: "An account with this email already exists. Sign in instead.",
  weak_password: "That password is too weak. Use a longer one with a mix of characters.",
  same_password: "Choose a password that is different from the old one.",
  email_address_invalid: "Enter a valid email address.",
  email_address_not_authorized: "We cannot send email to this address yet. Try Continue with Google, or contact the site owner.",
  over_email_send_rate_limit: "Too many emails were requested. Try again later.",
  over_request_rate_limit: "Too many attempts. Wait a few minutes and try again.",
  signup_disabled: "New registrations are turned off.",
  user_banned: "This account has been suspended. Contact your administrator.",
};
function check({ data, error }) {
  if (error) throw new Error(MESSAGES[error.code] ?? (error.name === "AuthRetryableFetchError" ? "The sign-in service is not reachable. Try again." : "That did not work. Check your details and try again."));
  return data;
}

/** One Supabase client for the whole visit. Two clients would compete for the same saved session. */
let connection;
function connect({ url, key }) {
  connection ??= import("@supabase/supabase-js").then(({ createClient }) => {
    const client = createClient(url, key, { auth: { flowType: "pkce" } });
    setTokenSource(async () => (await client.auth.getSession()).data.session?.access_token ?? null);
    return client;
  });
  return connection;
}

/** Signs people in with Supabase. Passwords go from the browser to Supabase and never to our API. */
export function AuthProvider() {
  const [state, setState] = useState({ loading: true });
  const [recovering, setRecovering] = useState(false);
  const client = useRef(null);
  const userId = useRef(null);
  const subscription = useRef(null);

  const loadUser = useCallback(async (session, preview) => {
    if (!session && !preview) return setState({ loading: false, user: null });
    try {
      setState({ loading: false, user: await api.me() });
    } catch (error) {
      setState({ loading: false, user: null, error, signedIn: !!session });
    }
  }, []);

  const start = useCallback(async () => {
    setState({ loading: true });
    try {
      const [status, config] = await Promise.all([api.status(), api.authConfig()]);
      if (!config) return await loadUser(null, status.dev_preview);
      client.current = await connect(config);
      // Listen before the session is read, because a reset link reports itself only once.
      subscription.current ??= client.current.auth.onAuthStateChange((event, session) => {
        if (event === "PASSWORD_RECOVERY") setRecovering(true);
        const id = session?.user.id ?? null;
        if (event === "INITIAL_SESSION" || id === userId.current) return; // Only the token was renewed.
        userId.current = id;
        // Supabase holds a lock during this call, so ask the API afterwards.
        setTimeout(() => (id ? loadUser(session) : start()), 0);
      }).data.subscription;
      const { data } = await client.current.auth.getSession();
      userId.current = data.session?.user.id ?? null;
      await loadUser(data.session, status.dev_preview);
    } catch (error) {
      setState({ loading: false, user: null, error });
    }
  }, [loadUser]);

  useEffect(() => {
    start();
    return () => { subscription.current?.unsubscribe(); subscription.current = null; };
  }, [start]);

  const auth = () => {
    if (!client.current) throw new Error("Accounts are not set up on this installation. Add SUPABASE_URL and SUPABASE_KEY for the API.");
    return client.current.auth;
  };
  const back = `${window.location.origin}/sign-in`;
  const value = {
    ...state,
    recovering,
    retry: start,
    signIn: async (email, password) => check(await auth().signInWithPassword({ email, password })),
    /** Returns true when the person is signed in straight away, and false when they must confirm their email. */
    signUp: async (email, password, full_name) => !!check(await auth().signUp({ email, password, options: { data: { full_name }, emailRedirectTo: back } })).session,
    signInWith: async (provider) => check(await auth().signInWithOAuth({ provider, options: { redirectTo: back } })),
    sendReset: async (email) => check(await auth().resetPasswordForEmail(email, { redirectTo: back })),
    savePassword: async (password) => { check(await auth().updateUser({ password })); setRecovering(false); },
    signOut: async () => { check(await auth().signOut({ scope: "local" })); },
    saveProfile: async (profile) => {
      const { error } = await client.current.rpc("update_my_profile", Object.fromEntries(Object.entries(profile).map(([name, text]) => [`new_${name}`, text])));
      if (error) throw new Error(error.code === "PGRST202" ? "Profiles cannot be saved yet. Run supabase/schema.sql in the Supabase SQL Editor first." : "Your profile could not be saved. Try again.");
      setState({ loading: false, user: await api.me() });
    },
    /** Google and others, when they are turned on in Supabase. */
    providers: async () => {
      const config = await api.authConfig();
      if (!config) return [];
      const reply = await fetch(`${config.url}/auth/v1/settings`, { headers: { apikey: config.key } });
      const { external = {} } = await reply.json();
      return [["google", "Google"], ["linkedin_oidc", "LinkedIn"]].filter(([id]) => external[id]);
    },
  };
  return <AuthContext value={value}><Outlet /></AuthContext>;
}
