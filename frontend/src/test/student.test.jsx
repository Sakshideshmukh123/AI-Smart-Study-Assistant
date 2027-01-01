import { screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { addDays, addMonths, dayOf, formatSeconds, toMoment, weekStart } from "../lib/dates";
import { BRANCHES } from "../lib/engineering";
import LECTURES from "../lib/videos.json";
import { asked, DOC, mockApi, NEW_STUDENT, NO_ANALYTICS, open, page, sent, SUBJECT, ZONE } from "./mockApi";

let replies;
beforeEach(() => { localStorage.clear(); replies = mockApi(); });
afterEach(() => vi.unstubAllGlobals());
const click = (name, role = "button") => screen.findByRole(role, { name }).then((element) => userEvent.click(element));

// --- Dates ---

test("days follow the chosen time zone", () => {
  expect(dayOf("2027-01-01T20:00:00Z", ZONE)).toBe("2027-01-02");
  expect(dayOf("2027-01-01T20:00:00Z", "America/New_York")).toBe("2027-01-01");
  expect(toMoment("2027-01-02", "00:00", ZONE)).toBe("2027-01-01T18:30:00.000Z");
  // Clocks change on these days.
  expect(toMoment("2027-03-14", "12:00", "America/New_York")).toBe("2027-03-14T16:00:00.000Z");
  expect(toMoment("2027-03-14", "00:00", "America/New_York")).toBe("2027-03-14T05:00:00.000Z");
  expect(toMoment("2027-11-07", "23:00", "America/New_York")).toBe("2027-11-08T04:00:00.000Z");
});

test("calendar steps cross months and years", () => {
  expect(addDays("2026-12-31", 1)).toBe("2027-01-01");
  expect(addMonths("2027-01-31", 1)).toBe("2027-02-01");
  expect(weekStart("2027-01-03")).toBe("2026-12-28");
  expect(formatSeconds(null)).toBe("Not recorded");
});

// --- Access ---

const user = (role) => ({ id: "u", email: "a@example.com", role, full_name: "Asha Rao", institution: "", course: "", study_year: "" });

test("without a session, the workspace asks for sign-in", async () => {
  replies["GET /status"] = { ai_configured: false, dev_preview: false };
  open("/student/goals");
  expect(await screen.findByRole("heading", { level: 1, name: "Sign in" })).toBeInTheDocument();
  expect(asked("/goals")).toEqual([]);
});

test("each role opens only its own workspace", async () => {
  replies["GET /me"] = user("Faculty");
  open("/student/dashboard");
  expect(await screen.findByText("This workspace is for another role")).toBeInTheDocument();
  expect(asked("/student/dashboard")).toEqual([]);
});

test("a signed-in student sees their name and no preview notice", async () => {
  replies["GET /me"] = user("Student");
  open("/student");
  expect(await screen.findByRole("heading", { level: 1 })).toHaveTextContent(/Good (morning|afternoon|evening), Asha/);
  expect(screen.queryByLabelText("Preview notice")).not.toBeInTheDocument();
});

test("a failed session check is explained", async () => {
  replies["GET /me"] = { status_code: 401, error: { code: "signed_out", message: "x" } };
  open("/student/dashboard");
  expect(await screen.findByRole("alert")).toHaveTextContent("Your session has ended");
});

test("the first visit saves the time zone of the browser", async () => {
  replies["GET /student/preferences"] = { timezone: "UTC", is_set: false };
  replies["PATCH /student/preferences"] = { timezone: ZONE, is_set: true };
  open("/student/dashboard");
  await waitFor(() => expect(sent("PATCH", "/student/preferences").length).toBeGreaterThan(0));
});

// --- Dashboard ---

test("a new student sees steps to start and no invented numbers", async () => {
  open("/student/dashboard");
  expect(await screen.findByText("0 of 3 steps done.")).toBeInTheDocument();
  const score = screen.getByText("Average score").closest("a");
  expect(score).toHaveTextContent("No results");
  expect(score).not.toHaveTextContent("%");
});

test("the dashboard shows saved records", async () => {
  replies["GET /student/dashboard"] = {
    ...NEW_STUDENT, stats: { ...NEW_STUDENT.stats, average_score: 70, assessments_completed: 4 }, subjects: [SUBJECT],
    onboarding: NEW_STUDENT.onboarding.map((s) => ({ ...s, done: true })),
  };
  open("/student/dashboard");
  expect(await screen.findByText("70%")).toBeInTheDocument();
  expect(screen.getByText("Quizzes done").closest("a")).toHaveTextContent("4");
  expect(screen.getByText("Too few answers")).toBeInTheDocument();
  expect(screen.queryByText("Get started")).not.toBeInTheDocument();
});

test("recommendations say they are rule-based and can be dismissed", async () => {
  replies["GET /recommendations"] = [{ id: "r1", title: "Revise Clustering", reason: "It needs work.", evidence: "1 of 4 right.", action_label: "Practise", action_url: "/student/assessments", priority: "high", status: "active" }];
  replies["PATCH /recommendations/r1"] = {};
  open("/student/dashboard");
  expect(await screen.findByText("1 of 4 right.")).toBeInTheDocument();
  expect(screen.getByText("Rule-based, not AI")).toBeInTheDocument();
  await click("Dismiss “Revise Clustering”");
  expect(sent("PATCH", "/recommendations/r1")).toEqual([{ status: "dismissed" }]);
});

// --- Library ---

test("documents can be filtered, renamed and retried", async () => {
  replies["GET /documents"] = [{ ...DOC, status: "failed", processing_error: "No text was found." }];
  replies["POST /documents/d1/process"] = DOC;
  replies["PATCH /documents/d1"] = DOC;
  open("/student/knowledge-library");
  expect(await screen.findByText("No text was found.")).toBeInTheDocument();
  await click("Try to read notes.pdf again");
  await userEvent.type(screen.getByRole("searchbox", { name: "Search names and text" }), "graph");
  await waitFor(() => expect(asked("/documents?").at(-1)).toContain("q=graph"));
  await click("Edit notes.pdf");
  const form = within(screen.getByRole("dialog"));
  await userEvent.clear(form.getByLabelText("Name"));
  await userEvent.type(form.getByLabelText("Name"), "Unit 1.pdf");
  await userEvent.click(form.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(sent("PATCH", "/documents/d1")).toEqual([{ filename: "Unit 1.pdf", category: "notes", subject_id: null }]));
});

test("each upload shows its own result", async () => {
  class FakeUpload {
    upload = {};
    open() {}
    send(form) {
      const bad = form.get("file").name === "bad.txt";
      this.upload.onprogress({ lengthComputable: true, loaded: 1, total: 2 });
      Object.assign(this, bad ? { status: 422, response: { error: { code: "empty", message: "The file is empty." } } } : { status: 202, response: DOC });
      setTimeout(() => this.onload());
    }
  }
  vi.stubGlobal("XMLHttpRequest", FakeUpload);
  open("/student/knowledge-library");
  await userEvent.upload(await screen.findByLabelText(/Choose or drop files/), [new File(["a"], "good.txt"), new File([""], "bad.txt")]);
  expect(await screen.findByText("good.txt was uploaded")).toBeInTheDocument();
  expect(await screen.findByText("bad.txt: The file is empty.")).toBeInTheDocument();
});

// --- Subjects ---

test("the university list is complete and has no repeated topics", () => {
  expect(BRANCHES).toHaveLength(9);
  const all = new Map(BRANCHES.flatMap((b) => b.semesters.flatMap((s) => s.subjects)).map((s) => [s.name, s.topics]));
  expect(all.size).toBe(82);
  for (const b of BRANCHES) expect(b.semesters.length, b.branch).toBe(b.branch === "Electrical Engineering" ? 5 : 6);
  for (const [name, topics] of all) {
    const titles = topics.map((t) => t.title.toLowerCase());
    expect(new Set(titles).size, name).toBe(titles.length);
    expect(topics.length, name).toBeGreaterThan(9);
    expect(topics.length, name).toBeLessThanOrEqual(80);
    expect(topics.every((t) => t.title.length > 1 && t.title.length <= 70 && /^Unit \d: \S/.test(t.description)), name).toBe(true);
  }
});

test("every lecture list belongs to a listed subject and topic", () => {
  const all = new Map(BRANCHES.flatMap((b) => b.semesters.flatMap((s) => s.subjects)).map((s) => [s.name, new Set(s.topics.map((t) => t.title))]));
  for (const [name, ids] of Object.entries(LECTURES.subjects)) {
    const videos = new Set(ids.flatMap((id) => LECTURES.playlists[id].videos.map(([v]) => v)));
    expect(all.has(name) && videos.size > 0, name).toBe(true);
    for (const [topic, video] of Object.entries(LECTURES.topics[name])) expect(all.get(name).has(topic) && videos.has(video), `${name}: ${topic}`).toBe(true);
  }
});

test("university subjects are added with their topics", async () => {
  replies["GET /subjects"] = [{ ...SUBJECT, name: "Operating System" }];
  replies["POST /subjects"] = SUBJECT;
  open("/student/subjects");
  await click("Add engineering subjects");
  const form = within(screen.getByRole("dialog"));
  await userEvent.click(form.getByRole("button", { name: "Add subjects" }));
  expect(await form.findByRole("alert")).toHaveTextContent("Choose at least one subject");
  await userEvent.selectOptions(form.getByLabelText("Semester"), "4");
  expect(form.getByRole("checkbox", { name: /Operating System/ })).toBeDisabled();
  await userEvent.click(form.getByRole("checkbox", { name: /Theory of Computation/ }));
  await userEvent.selectOptions(form.getByLabelText("Branch"), "Civil Engineering");
  await userEvent.click(form.getByRole("checkbox", { name: /Surveying/ }));
  await userEvent.click(form.getByRole("button", { name: "Add 2 subjects" }));
  await waitFor(() => expect(sent("POST", "/subjects").map((s) => s.name)).toEqual(["Theory of Computation", "Surveying"]));
  expect(sent("POST", "/subjects")[0].topics[0]).toEqual({ title: "Deterministic finite automata", description: "Unit 1: Finite State Machines" });
  await waitFor(() => expect(screen.queryByRole("dialog")).not.toBeInTheDocument());
});

const TOPIC = { id: "t1", title: "Clustering", description: "", evidence_key: "c", completed_at: null, accuracy: { correct: 0, answered: 0, percent: null, level: "not_tested" } };

test("completing a topic does not claim competency", async () => {
  replies["GET /subjects/s1"] = { ...SUBJECT, topics: [{ ...TOPIC, completed_at: "2027-01-01T00:00:00Z" }] };
  replies["PATCH /topics/t1"] = TOPIC;
  open("/student/subjects?subject=s1");
  const tick = await screen.findByRole("button", { name: "Clustering completed" });
  expect(tick).toHaveAttribute("aria-pressed", "true");
  expect(within(tick.closest("li")).getByText("Not tested")).toBeInTheDocument();
  await userEvent.click(tick);
  expect(sent("PATCH", "/topics/t1")).toEqual([{ is_completed: false }]);
});

test("deleting a subject asks first", async () => {
  replies["GET /subjects/s1"] = { ...SUBJECT, topics: [] };
  replies["DELETE /subjects/s1"] = {};
  open("/student/subjects?subject=s1");
  await click("Delete subject");
  expect(sent("DELETE")).toEqual([]);
  await userEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Delete" }));
  expect(await screen.findByRole("heading", { level: 1, name: "Subjects" })).toBeInTheDocument();
  expect(sent("DELETE")).toHaveLength(1);
});

// --- AI workspace ---

const ANSWER = { mode: "gemini", support: "partly", text: "Clustering groups points [1].", sources: [{ number: 1, document_id: "d1", filename: "notes.pdf", page: 2, excerpt: "K-Means groups points." }], subject_id: null, document_id: "d1" };
async function ask() {
  open("/student/ai-workspace?document=d1");
  await userEvent.type(await screen.findByLabelText("Your question"), "What is clustering?");
  await click("Ask");
}

test("a reply shows its support and sources, and can be kept as a note", async () => {
  replies["POST /study/generate"] = ANSWER;
  replies["POST /notes"] = { id: "n1" };
  await ask();
  expect(await screen.findByText("Partly supported. Check the sources")).toBeInTheDocument();
  expect(screen.getByText("[1] notes.pdf, page 2")).toBeInTheDocument();
  await click("Save as note");
  expect(await screen.findByRole("link", { name: "Open the note" })).toHaveAttribute("href", "/student/notes?note=n1");
  expect(sent("POST", "/study/generate")).toEqual([{ action: "ask", request: "What is clustering?", document_id: "d1", subject_id: null, count: 5 }]);
  expect(sent("POST", "/notes")[0]).toMatchObject({ origin: "ai", source_document_id: "d1", sources: [{ document_id: "d1", filename: "notes.pdf", page: 2 }] });
});

test("without Gemini, a saved note holds the passages and not the notice", async () => {
  replies["POST /study/generate"] = { ...ANSWER, mode: "search", text: "Gemini is not set up." };
  replies["POST /notes"] = { id: "n1" };
  await ask();
  await click("Save as note");
  await waitFor(() => expect(sent("POST", "/notes")[0]).toMatchObject({ origin: "manual", content: "> K-Means groups points.\n>\n> notes.pdf, page 2" }));
});

test("an unsupported reply is labelled and cannot be saved", async () => {
  replies["POST /study/generate"] = { ...ANSWER, support: "not_supported", text: "Your documents do not cover this.", sources: [] };
  await ask();
  expect(await screen.findByText("Not found in your documents")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Save as note" })).not.toBeInTheDocument();
});

test("without documents, Gemini answers from general knowledge and says so", async () => {
  replies["GET /status"] = { ai_configured: true, dev_preview: true };
  replies["GET /documents"] = [];
  replies["POST /study/generate"] = { ...ANSWER, support: "general", text: "Paging splits memory.", sources: [], document_id: null };
  replies["POST /notes"] = { id: "n1" };
  open("/student/ai-workspace");
  expect(await screen.findByText(/You have no documents yet, so Gemini answers/)).toBeInTheDocument();
  await userEvent.type(screen.getByLabelText("Your question"), "What is paging?");
  await click("Ask");
  expect(await screen.findByText("General knowledge, not from your documents")).toBeInTheDocument();
  await click("Save as note");
  await waitFor(() => expect(sent("POST", "/notes")[0]).toMatchObject({ origin: "ai", source_document_id: null, sources: [] }));
});

test("without documents and Gemini, asking is off", async () => {
  replies["GET /documents"] = [];
  open("/student/ai-workspace");
  expect(await screen.findByText(/Without documents, answers need Google Gemini/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Ask" })).toBeDisabled();
});

test("a question the documents cannot answer can use general knowledge", async () => {
  replies["GET /status"] = { ai_configured: true, dev_preview: true };
  replies["POST /study/generate"] = (body) => ({ ...ANSWER, sources: [], ...(body.use_documents === false ? { support: "general", text: "A general answer." } : { support: "not_supported", text: "Not covered." }) });
  await ask();
  await click("Answer from general knowledge");
  expect(await screen.findByText("A general answer.")).toBeInTheDocument();
  expect(sent("POST", "/study/generate")[1]).toMatchObject({ document_id: null, use_documents: false });
});

test("a request can be cancelled and tried again", async () => {
  const answered = fetch.getMockImplementation();
  let signal;
  fetch.mockImplementation((url, options) => {
    if (!url.endsWith("/study/generate") || signal) return answered(url, options);
    signal = options.signal;
    return new Promise((_, reject) => { signal.addEventListener("abort", () => reject(new DOMException("", "AbortError"))); });
  });
  replies["POST /study/generate"] = ANSWER;
  await ask();
  await click("Cancel");
  expect(signal.aborted).toBe(true);
  expect(screen.getByText("Cancelled")).toBeInTheDocument();
  await click("Try again");
  expect(await screen.findByText(/Clustering groups points/)).toBeInTheDocument();
});

test("tools that need Gemini are off without it", async () => {
  open("/student/ai-workspace");
  await userEvent.selectOptions(await screen.findByLabelText("What do you need?"), "concise_notes");
  expect(await screen.findByText(/Set GEMINI_API_KEY/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Create" })).toBeDisabled();
});

// --- Notes ---

const NOTE = { id: "n1", title: "Entropy", content: "Hello", subject_id: null, source_document_id: null, origin: "manual", tags: [], sources: [], is_pinned: false, is_favorite: false, created_at: "2027-01-01T00:00:00Z", updated_at: "2027-01-01T00:00:00Z" };
const openNote = (content = "Hello") => { replies["GET /notes/n1"] = { ...NOTE, content }; replies["PATCH /notes/n1"] = NOTE; return open("/student/notes?note=n1"); };

test("typing is saved once it stops", async () => {
  openNote();
  await userEvent.type(await screen.findByLabelText("Text"), " you");
  expect(screen.getByText("Not saved yet")).toBeInTheDocument();
  await waitFor(() => expect(sent("PATCH", "/notes/n1")).toEqual([{ content: "Hello you" }]), { timeout: 4000 });
  expect(await screen.findByText("Saved")).toBeInTheDocument();
});

test("leaving the page saves the last words", async () => {
  const { unmount } = openNote();
  await userEvent.type(await screen.findByLabelText("Text"), "!");
  unmount();
  await waitFor(() => expect(sent("PATCH", "/notes/n1")).toEqual([{ content: "Hello!" }]));
});

test("a failed save keeps the text and can be repeated", async () => {
  openNote();
  replies["PATCH /notes/n1"] = { error: { code: "x", message: "Disk full." } };
  await userEvent.type(await screen.findByLabelText("Text"), "!");
  expect(await screen.findByText("Disk full.", {}, { timeout: 4000 })).toBeInTheDocument();
  expect(screen.getByLabelText("Text")).toHaveValue("Hello!");
  replies["PATCH /notes/n1"] = NOTE;
  await click("Try again");
  expect(await screen.findByText("Saved")).toBeInTheDocument();
});

test("notes cannot run scripts or load outside images", async () => {
  const { container } = openNote('# Title\n\n<script>alert(1)</script><img src="x" onerror="alert(1)">\n\n![x](https://example.com/x.png) [go](javascript:alert(1))');
  await click("Preview", "tab");
  expect(screen.getByRole("heading", { name: "Title" })).toBeInTheDocument();
  expect(container.querySelector("[role=tabpanel] :is(script, img, [onerror], [href^=javascript])")).toBeNull();
});

// --- Goals, planner and focus ---

test("only manual goals can be updated by hand", async () => {
  const goal = { id: "g1", title: "Read", description: "", subject_id: null, goal_type: "skill", metric: "manual", target_value: 3, current_value: 1, priority: "low", start_date: "2027-01-01", deadline: null, status: "in_progress" };
  replies["GET /goals"] = page(goal, { ...goal, id: "g2", title: "Study", metric: "study_minutes" });
  replies["PATCH /goals/g1"] = goal;
  open("/student/goals?status=in_progress");
  await click("Add 1 to Read");
  expect(sent("PATCH", "/goals/g1")).toEqual([{ current_value: 2 }]);
  expect(screen.queryByRole("button", { name: "Add 1 to Study" })).not.toBeInTheDocument();
  expect(asked("/goals")[0]).toContain("status=in_progress");
});

test("a task is planned in the student's time zone", async () => {
  replies["POST /study-tasks"] = {};
  open("/student/study-planner");
  await click("New task");
  const form = within(screen.getByRole("dialog"));
  await userEvent.type(form.getByLabelText("Title"), "Revise");
  const set = async (label, value) => { await userEvent.clear(form.getByLabelText(label)); await userEvent.type(form.getByLabelText(label), value); };
  await set("Day", "2027-03-10");
  await set("Time", "09:00");
  await userEvent.click(form.getByRole("button", { name: "Save" }));
  await waitFor(() => expect(sent("POST", "/study-tasks")[0]).toMatchObject({ title: "Revise", scheduled_at: "2027-03-10T03:30:00.000Z", estimated_minutes: 30, deadline: null }));
});

test("the planner has day, week, month and late views", async () => {
  const at = new Date(Date.now() - 60_000).toISOString();
  replies["GET /study-tasks"] = page({ id: "k1", title: "Revise", description: "", subject_id: null, scheduled_at: at, deadline: null, estimated_minutes: 30, priority: "high", completed_at: null });
  open("/student/study-planner");
  for (const view of ["Day", "Month", "Week", "Late"]) {
    await click(view);
    await waitFor(() => expect(screen.getByText("Revise")).toBeInTheDocument());
  }
  await waitFor(() => expect(asked("/study-tasks").at(-1)).toContain("status=late"));
});

const SESSION = { id: "f1", subject_id: null, planned_minutes: 25, status: "running", active_seconds: 300, started_at: "2027-01-01T00:00:00Z", ended_at: null };

test("a running session continues after a refresh", async () => {
  replies["GET /study-sessions/open"] = SESSION;
  replies["PATCH /study-sessions/f1"] = { ...SESSION, status: "paused" };
  open("/student/focus-mode");
  expect(await screen.findByRole("timer")).toHaveTextContent(/^(20:00|19:5\d)$/);
  await click("Pause");
  expect(sent("PATCH", "/study-sessions/f1")).toEqual([{ action: "pause" }]);
  expect(await screen.findByRole("button", { name: "Resume" })).toBeInTheDocument();
});

test("a session that ran out is saved once and a break is offered", async () => {
  replies["GET /study-sessions/open"] = { ...SESSION, active_seconds: 1500 };
  replies["PATCH /study-sessions/f1"] = { ...SESSION, status: "completed", active_seconds: 1500 };
  open("/student/focus-mode");
  expect(await screen.findByText(/25 min saved/)).toBeInTheDocument();
  expect(sent("PATCH", "/study-sessions/f1")).toEqual([{ action: "complete" }]);
  await click("Short break");
  expect(screen.getByRole("timer")).toHaveTextContent(/^(05:00|04:59)$/);
  expect(JSON.parse(localStorage.getItem("examprep-break")).kind).toBe("short");
});

// --- Results, analytics and bookmarks ---

test("a past attempt can be reviewed by its mistakes", async () => {
  const q = { topic_title: "Clustering", options: ["A1", "B1", "C1", "D1"], explanation: "Proof.", filename: null, page: 1, answer: 0 };
  replies["GET /attempts/a1/results"] = { id: "q1", attempt_id: "a1", title: "Clustering", correct: 1, incorrect: 0, unanswered: 1, total: 2, percent: 50, is_retry: false, duration_seconds: null, submitted_at: "2027-01-01T00:00:00Z", questions: [{ ...q, question: "First?", chosen: 0, correct: true }, { ...q, question: "Second?", chosen: null, correct: false }] };
  open("/student/assessment-history?attempt=a1");
  expect(await screen.findByText("1. First?")).toBeInTheDocument();
  expect(screen.getByText("Not recorded")).toBeInTheDocument();
  await userEvent.selectOptions(screen.getByLabelText("Show"), "mistakes");
  expect(screen.queryByText("1. First?")).not.toBeInTheDocument();
  expect(screen.getByText("2. Second?")).toBeInTheDocument();
});

test("analytics without enough data shows no charts", async () => {
  open("/student/analytics");
  expect(await screen.findByText("Take a quiz to see your scores.")).toBeInTheDocument();
  expect(screen.queryByRole("img")).not.toBeInTheDocument();
});

test("analytics draws the saved results", async () => {
  const topic = { title: "Clustering", subject_id: "s1", correct: 1, answered: 4, percent: 25, level: "weak" };
  const score = { attempt_id: "a", title: "Quiz", is_retry: false, submitted_at: "2027-01-01T00:00:00Z" };
  replies["GET /student/analytics"] = {
    ...NO_ANALYTICS, days: [{ date: "2027-01-01", minutes: 25, assessments: 1 }], weeks: [{ start: "2026-12-28", minutes: 25 }], scores: [{ ...score, percent: 25 }, { ...score, percent: 75 }],
    subjects: [{ ...topic, id: "s1", name: "Data Science" }], topics: [topic], goals: { completed: 1, overdue: 1 }, active_days: 1, streak_days: 1, improvement: { recent: 70, previous: 50 }, attempts_needed: 0,
  };
  open("/student/analytics");
  expect(await screen.findByRole("img", { name: "Data Science: 25%" })).toBeInTheDocument();
  expect(screen.getByRole("img", { name: /Result 1, Quiz: 25%, Result 2, Quiz: 75%/ })).toBeInTheDocument();
  expect(screen.getByText("+20 points")).toBeInTheDocument();
});

test("bookmarks can be searched, annotated, opened and removed", async () => {
  replies["GET /bookmarks"] = page({ id: "b1", resource_type: "mistake", resource_id: "q1", attempt_id: "a1", title: "Second?", content: "Answer: A1", annotation: "", subject_id: null, created_at: "2027-01-01T00:00:00Z" });
  replies["PATCH /bookmarks/b1"] = {};
  replies["DELETE /bookmarks/b1"] = {};
  open("/student/bookmarks");
  expect(await screen.findByRole("link", { name: "Open Second?" })).toHaveAttribute("href", "/student/assessment-history?attempt=a1");
  await userEvent.selectOptions(screen.getByLabelText("Type"), "mistake");
  await waitFor(() => expect(asked("/bookmarks").at(-1)).toContain("resource_type=mistake"));
  await click("Edit bookmark Second?");
  await userEvent.type(screen.getByLabelText("Your comment"), "Again");
  await click("Save");
  await waitFor(() => expect(sent("PATCH", "/bookmarks/b1")).toEqual([{ annotation: "Again", subject_id: null }]));
  await click("Remove bookmark Second?");
  await click("Remove");
  await waitFor(() => expect(sent("DELETE", "/bookmarks/b1")).toHaveLength(1));
});

test("the timeline groups by day and filters", async () => {
  replies["GET /student/activities"] = page({ id: "x", activity_type: "goal_created", resource_type: "goal", resource_id: "g", title: "Read", created_at: "2026-12-31T20:00:00Z" });
  open("/student/activity");
  expect(await screen.findByRole("heading", { level: 2 })).toHaveTextContent(/2027/);
  await userEvent.type(screen.getByLabelText("From"), "2027-01-01");
  await waitFor(() => expect(asked("/student/activities").at(-1)).toContain("start=2026-12-31T18%3A30%3A00.000Z"));
});
