import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { mockApi, open } from "./mockApi";

const auth = vi.hoisted(() => ({}));
vi.mock("@supabase/supabase-js", () => ({ createClient: () => ({ auth }) }));

const ok = async () => ({ data: { session: null }, error: null });
let onChange;
beforeEach(() => {
  Object.assign(auth, {
    onAuthStateChange: (call) => { onChange = call; return { data: { subscription: { unsubscribe() {} } } }; },
    getSession: vi.fn(ok), signInWithPassword: vi.fn(ok), signUp: vi.fn(ok), signInWithOAuth: vi.fn(ok), resetPasswordForEmail: vi.fn(ok), updateUser: vi.fn(ok),
  });
  mockApi({ "GET /status": { ai_configured: false, dev_preview: false }, "GET /auth/config": { url: "https://x.supabase.co", key: "public" } });
  const api = fetch.getMockImplementation();
  fetch.mockImplementation((url, options) => (url.startsWith("https://x.supabase.co") ? Promise.resolve(new Response(JSON.stringify({ external: { google: true } }))) : api(url, options)));
});
afterEach(() => vi.unstubAllGlobals());
const click = (name, role = "button") => screen.findByRole(role, { name }).then((e) => userEvent.click(e));

test("Google is offered and starts the real flow", async () => {
  open("/sign-in");
  await click("Continue with Google");
  expect(auth.signInWithOAuth).toHaveBeenCalledWith({ provider: "google", options: { redirectTo: `${window.location.origin}/sign-in` } });
});

test("a wrong password is explained", async () => {
  auth.signInWithPassword.mockResolvedValue({ data: {}, error: { code: "invalid_credentials" } });
  open("/sign-in");
  await userEvent.type(await screen.findByLabelText("Email"), "a@example.com");
  await userEvent.type(screen.getByLabelText("Password"), "wrong");
  await userEvent.click(within(screen.getByRole("main")).getByRole("button", { name: "Sign in" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect email or password.");
});

test("an account can be created and confirmed by email", async () => {
  open("/sign-in");
  await click("Create an account");
  await userEvent.type(screen.getByLabelText("Full name"), " Asha Rao ");
  await userEvent.type(screen.getByLabelText("Email"), "a@example.com");
  await userEvent.type(screen.getByLabelText(/^Password/), "long enough");
  await click("Create account");
  expect(await screen.findByText(/Check your inbox/)).toBeInTheDocument();
  expect(auth.signUp.mock.calls[0][0]).toMatchObject({ email: "a@example.com", options: { data: { full_name: "Asha Rao" } } });
});

test("a forgotten password can be reset", async () => {
  open("/sign-in");
  await click("Forgot password?");
  await userEvent.type(screen.getByLabelText("Email"), "a@example.com");
  await click("Send reset link");
  expect(await screen.findByText(/reset link is on its way/)).toBeInTheDocument();
  onChange("PASSWORD_RECOVERY", null);
  await userEvent.type(await screen.findByLabelText("New password"), "another long one");
  await click("Save password");
  await waitFor(() => expect(auth.updateUser).toHaveBeenCalledWith({ password: "another long one" }));
});
