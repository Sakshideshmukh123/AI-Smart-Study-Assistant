/** The only file that talks to the API. */
const BASE = `${import.meta.env.VITE_API_URL ?? ""}/api/v1`;

export class ApiError extends Error {
  constructor(message, code) {
    super(message);
    this.code = code;
  }
}

async function request(path, options) {
  let response;
  try {
    response = await fetch(BASE + path, options);
  } catch {
    throw new ApiError("The API is not reachable. Check that it is running, then try again.", "offline");
  }
  if (response.status === 204) return null;
  const body = await response.json().catch(() => null);
  if (response.ok && body !== null) return body;
  if (response.status === 401) {
    throw new ApiError("The API needs a signed-in user. For local development, start it with DEV_PREVIEW=true.", "signed_out");
  }
  // Without the API's own error format, the reply came from the proxy or web server.
  if (!body?.error) throw new ApiError("The API is not reachable. Check that it is running, then try again.", "offline");
  throw new ApiError(body.error.message, body.error.code);
}

const post = (path, data) =>
  request(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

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
  runAgent: (goal) => post("/agent/runs", { goal }),
  writeAnswer: (data) => post("/answers", data),
  createStudyPlan: (data) => post("/study-plans", data),
  createBlueprint: (data) => post("/blueprints", data),
};
