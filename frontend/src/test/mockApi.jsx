import { render } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { vi } from "vitest";
import App from "../App";

export const ZONE = "Asia/Kolkata";
export const page = (...items) => ({ items, total: items.length, page: 1, page_size: 20 });
const day = (date, minutes) => ({ date, minutes, assessments: 0 });

export const DOC = {
  id: "d1", category: "notes", filename: "notes.pdf", file_type: "pdf", file_size: 52_000, status: "ready", processing_error: null, pages: 2, subject_id: null,
  folder: "", tags: [], is_favorite: false, has_original: true, created_at: "2027-01-01T00:00:00Z", last_opened_at: null,
};
export const SUBJECT = {
  id: "s1", name: "Data Science", description: "", priority: "high", target_date: null, status: "active", created_at: "2027-01-01T00:00:00Z", total_topics: 2,
  completed_topics: 1, documents: 0, notes: 0, assessments: 0, accuracy: { correct: 1, answered: 2, percent: null, level: "too_few" },
};
export const NEW_STUDENT = {
  profile: { full_name: "Preview", email: "", role: "Preview", institution: "", course: "", study_year: "" }, today: "2027-01-01", timezone: ZONE,
  stats: { study_minutes: 0, documents: 0, assessments_completed: 0, average_score: null, goals_completed: 0, streak_days: 0, notes: 0, upcoming_tasks: 0 },
  goals: [], tasks: [], documents: [], attempts: [], week: [day("2026-12-31", 0), day("2027-01-01", 0)], subjects: [], activities: [], recommendation: null,
  onboarding: ["subject", "document", "assessment"].map((key) => ({ key, done: false })),
};
export const NO_ANALYTICS = { today: "2027-01-01", days: [], weeks: [{ start: "2026-12-28", minutes: 0 }], months: [{ start: "2027-01-01", minutes: 0 }], scores: [], subjects: [], topics: [], goals: {}, active_days: 0, streak_days: 0, improvement: null, attempts_needed: 6 };

export const REWARDS = {
  streak_days: 3, longest_streak: 4, active_today: false, points: 260, level: 2, level_points: 10, level_target: 250, today_points: 20, daily_goal: 50, week: [{ date: "2026-12-31", active: true }, { date: "2027-01-01", active: false }],
  badges: [{ key: "a", title: "First step", text: "Study on one day", progress: 1, target: 1, earned: true }, { key: "b", title: "Full week", text: "Keep a 7-day streak", progress: 4, target: 7, earned: false }],
};
const KIND_TITLES = { aptitude: "Aptitude test", assessment: "Technical assessment", gd: "Group discussion", project: "Project discussion", technical: "Technical round", managerial: "Managerial round", hr: "HR round" };
export const PLACEMENT = {
  kinds: Object.entries(KIND_TITLES).map(([kind, title]) => ({ kind, title, completed: 0, latest: null, best: null, change: null })),
  average: null, strongest: [], weakest: [], plan: [], rounds: [], tracks: ["Computer and IT", "Civil"], resume: null,
};

/** Replies by "METHOD /path". Filters in the address are ignored unless a reply names them. A function gets the sent body. */
export function mockApi(extra = {}) {
  const replies = {
    "GET /status": { ai_configured: false, dev_preview: true },
    "GET /auth/config": null,
    "GET /me": { id: "u", email: "", role: "Preview", full_name: "", institution: "", course: "", study_year: "" },
    "GET /student/preferences": { timezone: ZONE, is_set: true },
    "GET /documents": [DOC],
    "GET /subjects": [SUBJECT],
    "GET /student/dashboard": NEW_STUDENT,
    "GET /student/analytics": NO_ANALYTICS,
    "GET /recommendations": [],
    "GET /student/rewards": REWARDS,
    "GET /videos/watched": [],
    "GET /placement": PLACEMENT,
    "GET /analysis/evidence-map": { total_syllabi: 0, total_papers: 0, total_notes: 0, topics: [], unmatched_questions: [] },
    "GET /study-sessions/open": null,
    ...Object.fromEntries(["/student/activities", "/notes", "/goals", "/study-tasks", "/study-sessions", "/assessments", "/attempts", "/bookmarks"].map((path) => [`GET ${path}`, page()])),
    ...extra,
  };
  vi.stubGlobal("fetch", vi.fn(async (url, { method = "GET", body } = {}) => {
    const path = `${method} ${url.replace("/api/v1", "")}`;
    let reply = path in replies ? replies[path] : replies[path.split("?")[0]];
    if (typeof reply === "function") reply = reply(body && JSON.parse(body));
    if (reply === undefined) throw new Error(`Unexpected request: ${path}`);
    return new Response(typeof reply === "string" ? reply : JSON.stringify(reply), { status: reply?.status_code ?? (reply?.error ? 502 : 200) });
  }));
  return replies;
}

export const open = (path) => render(<MemoryRouter initialEntries={[path]}><App /></MemoryRouter>);

/** Bodies sent with a method, in order. */
export const sent = (method, path) => fetch.mock.calls.filter(([url, o]) => o?.method === method && (!path || url === `/api/v1${path}`)).map(([, o]) => o.body && JSON.parse(o.body));
/** Addresses asked for with GET. */
export const asked = (path) => fetch.mock.calls.map(([url]) => url).filter((url) => url.startsWith(`/api/v1${path}`));
