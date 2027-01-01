import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { afterEach, beforeEach, expect, test, vi } from "vitest";
import App from "../App";
import { itemUrl, ROLES } from "../workspace/nav";

const DOC = { id: "1", category: "notes", filename: "notes.pdf", pages: 2, created_at: "2027-01-01T00:00:00Z" };
const MAP = {
  total_syllabi: 1, total_papers: 2, total_notes: 1,
  topics: [
    { key: "c", can_quiz: true, quiz: { correct: 1, answered: 4, level: "weak" }, title: "Clustering", unit: "Unit 3", paper_count: 2, priority: "study_first", notes_status: "covered", questions: [{ document: { id: "a", filename: "a.pdf" }, page: 4, question: "Explain K-Means." }], notes: [] },
    { key: "m", can_quiz: false, quiz: { correct: 0, answered: 0, level: "not_tested" }, title: "Metrics", unit: "Unit 4", paper_count: 1, priority: "find_notes", notes_status: "missing", questions: [], notes: [] },
  ],
  unmatched_questions: [{ document: { id: "a", filename: "a.pdf" }, page: null, question: "Explain poetry." }],
};
let replies;

beforeEach(() => {
  replies = {
    "GET /status": { ai_configured: false, dev_preview: true },
    "GET /documents": [DOC],
    "GET /analysis/questions": { total_papers: 2, questions: [{ question: "Define entropy.", paper_count: 2, papers: [{ id: "a", filename: "a.pdf" }], wordings: [{ question: "Define entropy.", paper: { id: "a", filename: "a.pdf" } }, { question: "What is entropy?", paper: { id: "b", filename: "b.pdf" } }] }] },
    "GET /analysis/evidence-map": MAP,
    "GET /analysis/evidence-map?use_quizzes=false": MAP,
    "GET /progress": { quizzes: [{ id: "q", submitted_at: "2027-01-01T00:00:00Z", correct: 1, total: 4 }], topics: [{ title: "Clustering", correct: 1, answered: 4, level: "weak" }] },
  };
  vi.stubGlobal("fetch", vi.fn(async (url, { method = "GET" } = {}) => {
    const reply = replies[`${method} ${url.replace("/api/v1", "")}`];
    if (reply === undefined) throw new Error(`Unexpected request: ${method} ${url}`);
    return new Response(typeof reply === "string" ? reply : JSON.stringify(reply), { status: reply.error ? 502 : 200 });
  }));
});
afterEach(() => vi.unstubAllGlobals());

const open = (path) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);

test("the landing page has every section and uses one product name", () => {
  const { container } = open("/");
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("One Intelligent Platform. Limitless Learning Possibilities.");
  for (const id of ["evidence-map", "features", "students", "faculty", "how-it-works", "agents", "global", "about", "faq"]) expect(container.querySelector(`#${id}`)).toBeInTheDocument();
  expect(container).toHaveTextContent("ExamPrep AI");
  expect(container).not.toHaveTextContent("SkillMentor");
});

const pages = Object.entries(ROLES).flatMap(([role, { items }]) => items.map((item) => [itemUrl(role, item), item]));
test.each(pages)("%s opens and says whether it is built", async (url, item) => {
  open(url);
  const heading = await screen.findByRole("heading", { level: 1 });
  const main = within(heading.closest("main"));
  if (item.page) expect(main.queryByText("What it will do")).not.toBeInTheDocument();
  else {
    expect(heading).toHaveTextContent(item.label);
    expect(main.getByText("Planned")).toBeInTheDocument();
  }
});

test("unknown addresses show a not-found page", () => {
  open("/nowhere");
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent("Page not found");
});

test("the theme can be switched", async () => {
  open("/");
  await userEvent.click(screen.getByRole("button", { name: "Switch to dark theme" }));
  expect(document.documentElement).toHaveClass("dark");
  await userEvent.click(screen.getByRole("button", { name: "Switch to light theme" }));
  expect(document.documentElement).not.toHaveClass("dark");
});

async function askAgent(goal) {
  open("/student/knowledge");
  await userEvent.type(await screen.findByLabelText("Your goal"), goal);
  await userEvent.click(screen.getByRole("button", { name: "Send" }));
}

test("an agent run shows the steps, sources and mode sent by the API", async () => {
  replies["POST /agent/runs"] = {
    mode: "local", text: "Here is **your plan**", downloads: [],
    steps: [{ tool: "search_study_materials", label: "Searched your notes", summary: "Found 1 line.", ok: true }, { tool: "x", label: "Built a plan", summary: "x failed", ok: false }],
    sources: [{ filename: "notes.pdf", excerpt: "K-Means is a method" }],
  };
  await askAgent("Search K-Means");
  expect(await screen.findByText("your plan")).toBeInTheDocument();
  expect(screen.getByText(/used fixed rules/)).toBeInTheDocument();
  await userEvent.click(screen.getByRole("tab", { name: "Activity" }));
  expect(screen.getByText("Searched your notes")).toHaveTextContent("done");
  expect(screen.getByText("Built a plan")).toHaveTextContent("failed");
  await userEvent.click(screen.getByRole("tab", { name: "Sources" }));
  expect(screen.getByText("K-Means is a method")).toBeInTheDocument();
});

test("a failed run shows the real error and no answer", async () => {
  replies["POST /agent/runs"] = { error: { code: "ai_failed", message: "quota exceeded" } };
  await askAgent("Make a plan");
  expect(await screen.findByRole("alert")).toHaveTextContent("quota exceeded");
  expect(screen.getByText("Failed")).toBeInTheDocument();
  expect(screen.queryByRole("button", { name: "Helpful" })).not.toBeInTheDocument();
});

test("Gemini features are off until Gemini is set up", async () => {
  open("/student/roadmap");
  expect(await screen.findByText(/Set GEMINI_API_KEY/)).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Build my plan" })).toBeDisabled();
});

test("an unreachable API is explained", async () => {
  fetch.mockRejectedValue(new TypeError("network"));
  open("/student/revision");
  expect(await screen.findByRole("alert")).toHaveTextContent("The API is not reachable");
});

test("deleting a document asks first", async () => {
  open("/faculty/library");
  await userEvent.click(await screen.findByRole("button", { name: "Delete notes.pdf" }));
  const dialog = screen.getByRole("dialog");
  expect(dialog).toHaveTextContent("Delete this document?");
  expect(fetch.mock.calls.some(([, options]) => options?.method === "DELETE")).toBe(false);
  await userEvent.click(within(dialog).getByRole("button", { name: "Cancel" }));
  expect(screen.queryByText("Delete this document?")).not.toBeInTheDocument();
});

test("search finds pages and documents", async () => {
  open("/faculty");
  await screen.findByRole("heading", { level: 1 });
  await userEvent.keyboard("{Control>}k{/Control}");
  await userEvent.type(screen.getByRole("searchbox"), "notes");
  expect(within(screen.getByRole("dialog")).getByRole("link", { name: "notes.pdf" })).toBeInTheDocument();
});

test("the revision chart counts questions per paper", async () => {
  open("/student/revision");
  expect(await screen.findByRole("img", { name: "a.pdf: 1 questions" })).toBeInTheDocument();
});

test("the evidence map shows proof for each topic and can be filtered", async () => {
  open("/student/evidence");
  expect(await screen.findByText("Explain K-Means.")).toBeInTheDocument();
  expect(screen.getByText("a.pdf, page 4")).toBeInTheDocument();
  expect(screen.getByText("Questions not linked to a topic (1)")).toBeInTheDocument();
  await userEvent.selectOptions(screen.getByLabelText("Show"), "find_notes");
  expect(screen.queryByText("Clustering")).not.toBeInTheDocument();
  expect(screen.getByText("Metrics")).toBeInTheDocument();
});

test("the evidence map asks for a syllabus first", async () => {
  replies["GET /analysis/evidence-map?use_quizzes=false"] = { ...MAP, total_syllabi: 0, topics: [] };
  open("/faculty/coverage");
  expect(await screen.findByText("Add a syllabus to begin")).toBeInTheDocument();
});

test("reworded questions can be compared", async () => {
  open("/student/revision");
  expect(await screen.findByText("Compare 2 wordings")).toBeInTheDocument();
  expect(screen.getByText("What is entropy?")).toBeInTheDocument();
});

const QUIZ = { id: "q1", mode: "notes", questions: [{ topic_title: "Clustering", question: "K-Means is a _____ method.", options: ["Clustering", "Boosting", "Entropy", "Recall"] }] };

test("a quiz is marked by the API and shows the proof", async () => {
  replies["POST /quizzes"] = QUIZ;
  replies["POST /quizzes/q1/answers"] = { id: "q1", correct: 0, total: 1, questions: [{ ...QUIZ.questions[0], chosen: 1, answer: 0, correct: false, explanation: "K-Means is a clustering method.", filename: "notes.pdf", page: 2 }] };
  open("/student/assessments?topic=c");
  await userEvent.click(await screen.findByRole("button", { name: "Start quiz" }));
  await userEvent.click(await screen.findByRole("radio", { name: "Boosting" }));
  await userEvent.click(screen.getByRole("button", { name: "Check my answers" }));
  expect(await screen.findByText("You got 0 of 1 right")).toBeInTheDocument();
  expect(screen.getByText("notes.pdf, page 2")).toBeInTheDocument();
  const sent = fetch.mock.calls.filter(([, o]) => o?.method === "POST").map(([, o]) => JSON.parse(o.body));
  expect(sent).toEqual([{ topic: "c", count: 5, use_ai: false }, { answers: [1] }]);
});

const lines = (...events) => events.map((e) => `${JSON.stringify(e)}\n`).join("");
const finished = (agent, summary, status = "done") => [{ type: "agent_started", agent }, { type: "agent_finished", agent, status, summary, ms: 2 }];

test("the coach shows only the steps that happened", async () => {
  replies["POST /coach/runs"] = lines(
    { type: "team" }, { type: "decision", next: "planner", reason: "The gaps are ranked" }, ...finished("planner", "Draft 1"),
    ...finished("reviewer", "Sent back."), ...finished("planner", "Draft 2"), ...finished("reviewer", "Passed."),
    { type: "decision", next: "finish", reason: "All done" },
    { type: "result", plan: [{ day: 1, sessions: [{ topic: "c", title: "Clustering", minutes: 30, activity: "Study", why: "asked in 3 of 3 papers" }] }], warnings: [], quiz: null, lesson: null },
  );
  open("/student/coach");
  await userEvent.click(await screen.findByRole("button", { name: "Start the team" }));
  expect(await screen.findByText("Why: asked in 3 of 3 papers")).toBeInTheDocument();
  expect(screen.getByText("Sent back.")).toBeInTheDocument();
  expect(screen.getAllByText("Done 2 times")).toHaveLength(2);
  expect(screen.getAllByText("Not used")).toHaveLength(4);
});

test("a coach run that is cut off is reported", async () => {
  replies["POST /coach/runs"] = lines({ type: "team" });
  open("/student/coach");
  await userEvent.click(await screen.findByRole("button", { name: "Start the team" }));
  expect(await screen.findByRole("alert")).toHaveTextContent("closed before the run finished");
});
