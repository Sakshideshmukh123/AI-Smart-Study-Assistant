import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { mockApi, open, PLACEMENT, sent, SUBJECT } from "./mockApi";

let replies;
beforeEach(() => { localStorage.clear(); replies = mockApi(); });
afterEach(() => { vi.useRealTimers(); vi.unstubAllGlobals(); });
const click = (name, role = "button") => screen.findByRole(role, { name }).then((element) => userEvent.click(element));

// --- Placement ---

const RESUME = { filename: "cv.pdf", words: 300, preview: "Asha Rao", updated_at: "2027-01-01T00:00:00Z" };
const ROUND = { id: "r1", kind: "aptitude", title: "Aptitude test", track: "Computer and IT", role: "", status: "open", score: null, started_at: "2027-01-01T00:00:00Z", completed_at: null, topic: "", questions: [], turns: [], answers_left: 0, seconds_left: 1200, report: null };
const Q = (question) => ({ section: "Logical reasoning", question, options: ["W", "X", "Y", "Z"] });
const TEST = { ...ROUND, questions: [Q("First?"), Q("Second?")] };
const HR = { ...ROUND, kind: "hr", title: "HR round", seconds_left: null, answers_left: 2, turns: [{ speaker: "Interviewer", text: "Introduce yourself." }] };

test("without Gemini only the tests can start", async () => {
  open("/student/placement");
  expect(await screen.findByRole("button", { name: "Start Aptitude test" })).toBeEnabled();
  expect(screen.getByRole("button", { name: "Start Technical assessment" })).toBeEnabled();
  for (const name of ["Group discussion", "Project discussion", "Technical round", "Managerial round", "HR round"]) expect(screen.getByRole("button", { name: `Start ${name}, needs gemini` })).toBeDisabled();
  expect(screen.getByText(/Both tests work without it/)).toBeInTheDocument();
});

test("interviews wait for a resume", async () => {
  replies["GET /status"] = { ai_configured: true, dev_preview: true };
  open("/student/placement");
  expect(await screen.findByRole("button", { name: "Start HR round, needs your resume" })).toBeDisabled();
  expect(screen.getByRole("button", { name: "Start Group discussion" })).toBeEnabled();
  replies["PUT /placement/resume"] = RESUME;
  replies["GET /placement"] = { ...PLACEMENT, resume: RESUME };
  await userEvent.upload(screen.getByLabelText(/Upload your resume/), new File(["x"], "cv.pdf"));
  expect(await screen.findByRole("button", { name: "Start HR round" })).toBeEnabled();
  expect(screen.getByText("300 words read")).toBeInTheDocument();
});

test("a test keeps its answers after a refresh and explains mistakes", async () => {
  replies["POST /placement/rounds"] = TEST;
  replies["GET /placement/rounds/r1"] = TEST;
  const first = open("/student/placement");
  await userEvent.type(await screen.findByLabelText("Job role"), "Tester");
  await click("Start Aptitude test");
  await userEvent.click((await screen.findAllByRole("radio", { name: "X" }))[0]);
  expect(sent("POST", "/placement/rounds")).toEqual([{ kind: "aptitude", role: "Tester", track: "Computer and IT" }]);
  first.unmount();
  open("/student/placement?round=r1");
  expect((await screen.findAllByRole("radio", { name: "X" }))[0]).toBeChecked();
  const marked = (q, chosen) => ({ ...q, chosen, answer: 1, correct: chosen === 1, explanation: "Because X." });
  replies["POST /placement/rounds/r1/submit"] = { ...TEST, status: "completed", score: 50, report: { areas: [{ name: "Logical reasoning", score: 50 }], questions: [marked(TEST.questions[0], 1), marked(TEST.questions[1], null)], correct: 1, total: 2, seconds: 60, over_time: false, strengths: [], improvements: [{ area: "Logical reasoning", advice: "Review.", practice: "Again." }] } };
  await click("Submit the test");
  expect(screen.getByText(/1 question is not answered/)).toBeInTheDocument();
  await click("Submit");
  expect(await screen.findByText("50%", { selector: "p" })).toBeInTheDocument();
  expect(sent("POST", "/placement/rounds/r1/submit")).toEqual([{ answers: [1, null] }]);
  expect(screen.getByText("2. Second?")).toBeInTheDocument();
  expect(screen.queryByText("1. First?")).not.toBeInTheDocument();
  expect(localStorage.getItem("examprep-test-r1")).toBeNull();
});

test("a test is submitted when the time is over", async () => {
  replies["GET /placement/rounds/r1"] = { ...TEST, seconds_left: 1 };
  replies["POST /placement/rounds/r1/submit"] = { error: { code: "x", message: "Offline." } };
  open("/student/placement?round=r1");
  await screen.findByText("1. First?");
  await waitFor(() => expect(sent("POST", "/placement/rounds/r1/submit")).toEqual([{ answers: [null, null] }]), { timeout: 4000 });
});

test("an interview goes question by question and ends with an analysis", async () => {
  replies["GET /placement/rounds/r1"] = HR;
  open("/student/placement?round=r1");
  expect(await screen.findByText("Introduce yourself.")).toBeInTheDocument();
  const answer = screen.getByLabelText("Your answer");
  replies["POST /placement/rounds/r1/answer"] = { error: { code: "ai_failed", message: "quota exceeded" } };
  await userEvent.type(answer, "I am Asha.");
  await click("Send");
  expect(await screen.findByRole("alert")).toHaveTextContent("quota exceeded");
  expect(answer).toHaveValue("I am Asha.");
  const turns = [...HR.turns, { speaker: "You", text: "I am Asha." }, { speaker: "Interviewer", text: "Why this role?" }];
  replies["POST /placement/rounds/r1/answer"] = { ...HR, answers_left: 1, turns };
  await click("Send");
  expect(await screen.findByText("Why this role?")).toBeInTheDocument();
  expect(screen.getByText("1 answer left")).toBeInTheDocument();
  expect(answer).toHaveValue("");
  replies["POST /placement/rounds/r1/finish"] = { ...HR, status: "completed", score: 60, turns, report: { areas: [{ name: "Motivation", score: 60 }], summary: "Clear.", strengths: ["Honest"], improvements: [{ area: "Motivation", advice: "Say why.", practice: "Write 3 reasons." }], answers: [{ score: 6, feedback: "Too short.", better: "I am Asha, and…" }] } };
  await click("Finish early");
  expect(await screen.findByText("Too short.")).toBeInTheDocument();
  expect(screen.getByRole("progressbar", { name: "Motivation" })).toHaveAttribute("aria-valuenow", "60");
  expect(screen.getByText("Practice: Write 3 reasons.")).toBeInTheDocument();
  expect(screen.getByText(/from your text only/)).toBeInTheDocument();
});

test("the analysis shows weak areas and what to practise", async () => {
  replies["GET /placement"] = {
    ...PLACEMENT, average: 55, kinds: PLACEMENT.kinds.map((k) => (k.kind === "hr" ? { ...k, completed: 2, latest: 55, best: 60, change: -5 } : k)),
    weakest: [{ kind: "hr", name: "Motivation", score: 40, rounds: 2 }], plan: [{ kind: "hr", area: "Motivation", score: 40, advice: "Say why.", practice: "Write 3 reasons." }], rounds: [{ ...HR, status: "completed", score: 55 }],
  };
  replies["DELETE /placement/rounds/r1"] = {};
  open("/student/placement");
  const analysis = within(await screen.findByRole("region", { name: "Your analysis" }));
  expect(analysis.getByText("Average of 1 of 7 round types")).toBeInTheDocument();
  expect(analysis.getByText("-5")).toBeInTheDocument();
  expect(analysis.getByRole("progressbar", { name: "Motivation (HR round)" })).toHaveAttribute("aria-valuenow", "40");
  await click("Delete HR round");
  await click("Delete");
  await waitFor(() => expect(sent("DELETE", "/placement/rounds/r1")).toHaveLength(1));
});

// --- Lectures and rewards ---

test("YouTube is contacted only after pressing play, and a lecture can be marked", async () => {
  const subject = { ...SUBJECT, name: "Operating System" };
  replies["GET /subjects"] = [subject];
  replies["GET /subjects/s1"] = { ...subject, topics: [{ id: "t1", title: "Thrashing" }, { id: "t2", title: "My own topic" }] };
  const { container } = open("/student/videos");
  await click("Thrashing");
  expect(container.querySelector("iframe")).toBeNull();
  await click(/Play the lecture/);
  const id = container.querySelector("iframe").src.match(/^https:\/\/www\.youtube-nocookie\.com\/embed\/([\w-]{11})\?/)[1];
  replies[`PUT /videos/${id}/watched`] = {};
  replies["GET /videos/watched"] = [id];
  await click("Mark as watched");
  expect(await screen.findByRole("button", { name: "Watched" })).toHaveAttribute("aria-pressed", "true");
  expect(screen.getByRole("link", { name: /My own topic/ })).toHaveAttribute("href", expect.stringContaining("search_query=My%20own%20topic"));
});

test("a subject without a list offers a search", async () => {
  const subject = { ...SUBJECT, name: "My elective" };
  replies["GET /subjects"] = [subject];
  replies["GET /subjects/s1"] = { ...subject, topics: [] };
  open("/student/videos?subject=s1");
  expect(await screen.findByText("No lecture list for this subject yet")).toBeInTheDocument();
});

test("the streak and badges are shown", async () => {
  open("/student/dashboard");
  expect(await screen.findByText("3-day streak")).toBeInTheDocument();
  expect(screen.getByRole("progressbar", { name: "20 of 50 points today" })).toHaveAttribute("aria-valuenow", "40");
  await click("Streak: 3 days", "link");
  expect(await screen.findByText("Longest: 4 days")).toBeInTheDocument();
  expect(screen.getByText("Earned")).toBeInTheDocument();
  expect(screen.getByRole("progressbar", { name: "4 of 7" })).toBeInTheDocument();
});
