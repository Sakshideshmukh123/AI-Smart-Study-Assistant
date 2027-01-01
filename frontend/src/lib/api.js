/** The only file that talks to the API. */
const BASE = `${import.meta.env.VITE_API_URL ?? ""}/api/v1`;

export class ApiError extends Error {
  constructor(message, code) {
    super(message);
    this.code = code;
  }
}

async function send(path, options) {
  try {
    return await fetch(BASE + path, options);
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new ApiError("The API is not reachable. Check that it is running, then try again.", "offline");
  }
}

async function request(path, options) {
  const response = await send(path, options);
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (response.ok && body !== null) return body;
  throw asError(response, body);
}

function asError(response, body) {
  if (response.status === 401) {
    return new ApiError("The API needs a signed-in user. For local development, start it with DEV_PREVIEW=true.", "signed_out");
  }
  // Without the API's own error format, the reply came from the proxy or web server.
  if (!body?.error) return new ApiError("The API is not reachable. Check that it is running, then try again.", "offline");
  return new ApiError(body.error.message, body.error.code);
}

const json = (data) => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });
const post = (path, data) => request(path, json(data));

/** Read a reply that sends one JSON event per line, and pass on each event as it arrives. */
async function postStream(path, data, onEvent, signal) {
  const response = await send(path, { ...json(data), signal });
  if (!response.ok) throw asError(response, await response.json().catch(() => null));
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
  deleteDocument: (id) => request(`/documents/${id}`, { method: "DELETE" }),
  analyseQuestions: () => request("/analysis/questions"),
  evidenceMap: () => request("/analysis/evidence-map"),
  syllabusCoverage: () => request("/analysis/evidence-map?use_quizzes=false"),
  createQuiz: (data) => post("/quizzes", data),
  submitQuiz: (id, answers) => post(`/quizzes/${id}/answers`, { answers }),
  progress: () => request("/progress"),
  runCoach: (data, onEvent, signal) => postStream("/coach/runs", data, onEvent, signal),
  runAgent: (goal) => post("/agent/runs", { goal }),
  writeAnswer: (data) => post("/answers", data),
  createStudyPlan: (data) => post("/study-plans", data),
  createBlueprint: (data) => post("/blueprints", data),
};
