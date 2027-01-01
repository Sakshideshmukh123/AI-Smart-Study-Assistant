/** The only file that talks to the API. */
const BASE = `${import.meta.env.VITE_API_URL ?? ""}/api/v1`;

export class ApiError extends Error {
  constructor(message, code) {
    super(message);
    this.code = code;
  }
}

let getToken = async () => null;
/** The sign-in code says here how to get the current access token. */
export const setTokenSource = (source) => { getToken = source; };

const offline = () => new ApiError("The API is not reachable. Check that it is running, then try again.", "offline");

async function send(path, options = {}) {
  const token = await getToken();
  const headers = { ...options.headers, ...(token && { Authorization: `Bearer ${token}` }) };
  try {
    return await fetch(BASE + path, { ...options, headers });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw offline();
  }
}

async function request(path, options) {
  const response = await send(path, options);
  if (response.status === 204) return null;
  const body = await response.json().catch(() => undefined);
  if (response.ok && body !== undefined) return body;
  throw asError(response.status, body);
}

function asError(status, body) {
  if (status === 401) return new ApiError("Your session has ended. Sign in again to continue.", "signed_out");
  // Without the API's own error format, the reply came from the proxy or web server.
  if (!body?.error) return offline();
  return new ApiError(body.error.message, body.error.code);
}

const json = (data, method = "POST") => ({ method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
const post = (path, data, signal) => request(path, { ...json(data), signal });
const patch = (path, data) => request(path, json(data, "PATCH"));
const remove = (path) => request(path, { method: "DELETE" });

/** Add filters to an address. Empty values are left out. */
function withQuery(path, filters = {}) {
  const query = new URLSearchParams(Object.entries(filters).filter(([, value]) => value !== undefined && value !== null && value !== "" && value !== false));
  return query.size ? `${path}?${query}` : path;
}

/** Upload a file and report the percentage sent. fetch cannot report upload progress. */
async function uploadFile(path, file, fields, onProgress) {
  const token = await getToken();
  const form = new FormData();
  for (const [name, value] of Object.entries(fields)) if (value) form.append(name, value);
  form.append("file", file);
  return new Promise((resolve, reject) => {
    const call = new XMLHttpRequest();
    call.open("POST", BASE + path);
    if (token) call.setRequestHeader("Authorization", `Bearer ${token}`);
    call.responseType = "json";
    call.upload.onprogress = (event) => event.lengthComputable && onProgress(Math.round((event.loaded / event.total) * 100));
    call.onload = () => (call.status < 300 && call.response ? resolve(call.response) : reject(asError(call.status, call.response)));
    call.onerror = () => reject(offline());
    call.send(form);
  });
}

async function file(path) {
  const response = await send(path);
  if (!response.ok) throw asError(response.status, await response.json().catch(() => undefined));
  return response.blob();
}

/** Read a reply that sends one JSON event per line, and pass on each event as it arrives. */
async function postStream(path, data, onEvent, signal) {
  const response = await send(path, { ...json(data), signal });
  if (!response.ok) throw asError(response.status, await response.json().catch(() => undefined));
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let rest = "";
  let last;
  for (;;) {
    const { done, value } = await reader.read();
    rest += decoder.decode(value, { stream: !done });
    const lines = rest.split("\n");
    rest = lines.pop();
    for (const line of lines.filter(Boolean)) onEvent((last = JSON.parse(line)));
    if (done) break;
  }
  if (!["result", "error"].includes(last?.type)) throw new ApiError("The connection closed before the run finished. Try again.", "incomplete");
}

export const api = {
  status: () => request("/status"),
  listDocuments: () => request("/documents"),
  uploadDocument(file, category) {
    const form = new FormData();
    form.append("category", category);
    form.append("file", file);
    return request("/documents", { method: "POST", body: form });
  },
  deleteDocument: (id) => remove(`/documents/${id}`),
  analyseQuestions: () => request("/analysis/questions"),
  evidenceMap: (subject_id) => request(withQuery("/analysis/evidence-map", { subject_id })),
  syllabusCoverage: () => request("/analysis/evidence-map?use_quizzes=false"),
  createQuiz: (data) => post("/quizzes", data),
  progress: () => request("/progress"),
  runCoach: (data, onEvent, signal) => postStream("/coach/runs", data, onEvent, signal),
  runAgent: (goal) => post("/agent/runs", { goal }),
  writeAnswer: (data) => post("/answers", data),
  createStudyPlan: (data) => post("/study-plans", data),
  createBlueprint: (data) => post("/blueprints", data),

  authConfig: () => request("/auth/config"),
  me: () => request("/me"),
  dashboard: () => request("/student/dashboard"),
  analytics: () => request("/student/analytics"),
  rewards: () => request("/student/rewards"),
  watchedVideos: () => request("/videos/watched"),
  setWatched: (id, value) => request(`/videos/${id}/watched`, { method: value ? "PUT" : "DELETE" }),

  placement: () => request("/placement"),
  saveResume(file) {
    const form = new FormData();
    form.append("file", file);
    return request("/placement/resume", { method: "PUT", body: form });
  },
  deleteResume: () => remove("/placement/resume"),
  startRound: (data) => post("/placement/rounds", data),
  placementRound: (id) => request(`/placement/rounds/${id}`),
  answerRound: (id, text) => post(`/placement/rounds/${id}/answer`, { text }),
  finishRound: (id) => post(`/placement/rounds/${id}/finish`, {}),
  submitRound: (id, answers) => post(`/placement/rounds/${id}/submit`, { answers }),
  deleteRound: (id) => remove(`/placement/rounds/${id}`),

  activities: (filters) => request(withQuery("/student/activities", filters)),
  preferences: () => request("/student/preferences"),
  savePreferences: (data) => patch("/student/preferences", data),

  findDocuments: (filters) => request(withQuery("/documents", filters)),
  addDocument: (item, fields, onProgress) => uploadFile("/documents/upload", item, fields, onProgress),
  readDocument: (id) => request(`/documents/${id}`),
  documentFile: (id) => file(`/documents/${id}/file`),
  processDocument: (id) => request(`/documents/${id}/process`, { method: "POST" }),
  saveDocument: (id, data) => patch(`/documents/${id}`, data),

  subjects: () => request("/subjects"),
  subject: (id) => request(`/subjects/${id}`),
  createSubject: (data) => post("/subjects", data),
  saveSubject: (id, data) => patch(`/subjects/${id}`, data),
  deleteSubject: (id) => remove(`/subjects/${id}`),
  addTopic: (subjectId, data) => post(`/subjects/${subjectId}/topics`, data),
  importTopics: (subjectId, documentId) => post(`/subjects/${subjectId}/topics/import`, { document_id: documentId }),
  saveTopic: (id, data) => patch(`/topics/${id}`, data),
  deleteTopic: (id) => remove(`/topics/${id}`),

  generate: (data, signal) => post("/study/generate", data, signal),

  notes: (filters) => request(withQuery("/notes", filters)),
  note: (id) => request(`/notes/${id}`),
  createNote: (data) => post("/notes", data),
  saveNote: (id, data) => patch(`/notes/${id}`, data),
  deleteNote: (id) => remove(`/notes/${id}`),
  exportNote: (id, format) => file(`/notes/${id}/export?format=${format}`),

  goals: (filters) => request(withQuery("/goals", filters)),
  createGoal: (data) => post("/goals", data),
  saveGoal: (id, data) => patch(`/goals/${id}`, data),
  deleteGoal: (id) => remove(`/goals/${id}`),

  tasks: (filters) => request(withQuery("/study-tasks", filters)),
  createTask: (data) => post("/study-tasks", data),
  saveTask: (id, data) => patch(`/study-tasks/${id}`, data),
  deleteTask: (id) => remove(`/study-tasks/${id}`),

  openSession: () => request("/study-sessions/open"),
  sessions: (filters) => request(withQuery("/study-sessions", filters)),
  startSession: (data) => post("/study-sessions", data),
  changeSession: (id, action) => patch(`/study-sessions/${id}`, { action }),

  assessments: (filters) => request(withQuery("/assessments", filters)),
  startAttempt: (quizId) => request(`/assessments/${quizId}/attempts`, { method: "POST" }),
  attempts: (filters) => request(withQuery("/attempts", filters)),
  submitAttempt: (id, answers) => post(`/attempts/${id}/submit`, { answers }),
  attemptResults: (id) => request(`/attempts/${id}/results`),

  recommendations: () => request("/recommendations"),
  setRecommendation: (id, status) => patch(`/recommendations/${id}`, { status }),

  bookmarks: (filters) => request(withQuery("/bookmarks", filters)),
  createBookmark: (data) => post("/bookmarks", data),
  saveBookmark: (id, data) => patch(`/bookmarks/${id}`, data),
  deleteBookmark: (id) => remove(`/bookmarks/${id}`),
};
