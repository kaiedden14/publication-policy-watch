import type {
  CreateDocumentsResult,
  DocumentFilters,
  DocumentItem,
  DocumentList,
  Meta,
  Report,
  Stats,
  Timeline,
} from "./types";

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const ADMIN_TOKEN = process.env.NEXT_PUBLIC_ADMIN_TOKEN;

class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (ADMIN_TOKEN) headers.set("X-Admin-Token", ADMIN_TOKEN);

  const res = await fetch(`${BASE}${path}`, { ...init, headers, cache: "no-store" });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      detail = (await res.json()).detail ?? detail;
    } catch {
      /* non-json error */
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

function qs(params: Record<string, string | number | undefined>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== "" && v !== null) sp.set(k, String(v));
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export const api = {
  base: BASE,

  // documents
  listDocuments: (filters: DocumentFilters = {}, page = 1, page_size = 100) =>
    req<DocumentList>(`/documents${qs({ ...filters, page, page_size })}`),
  getDocument: (id: string) => req<DocumentItem>(`/documents/${id}`),
  createDocuments: (urls: string[], month: string) =>
    req<CreateDocumentsResult>(`/documents`, {
      method: "POST",
      body: JSON.stringify({ urls, month }),
    }),
  uploadDocument: (file: File, month: string) => {
    const fd = new FormData();
    fd.append("file", file);
    fd.append("month", month);
    return req<DocumentItem>(`/documents/upload`, { method: "POST", body: fd });
  },
  approveDocument: (id: string, approver = "admin") =>
    req<DocumentItem>(`/documents/${id}/approve`, {
      method: "POST",
      body: JSON.stringify({ approver }),
    }),
  rejectDocument: (id: string, approver = "admin") =>
    req<DocumentItem>(`/documents/${id}/reject`, {
      method: "POST",
      body: JSON.stringify({ approver }),
    }),

  // timeline / stats / meta
  getTimeline: () => req<Timeline>(`/timeline`),
  getStats: () => req<Stats>(`/stats`),
  getMeta: () => req<Meta>(`/meta`),

  // reports
  listReports: () => req<Report[]>(`/reports`),
  getReport: (id: string) => req<Report>(`/reports/${id}`),
  createReport: (year: number, quarter: number) =>
    req<Report>(`/reports`, { method: "POST", body: JSON.stringify({ year, quarter }) }),
  deleteReport: (id: string) => req<void>(`/reports/${id}`, { method: "DELETE" }),
  reportPdfUrl: (id: string) => `${BASE}/reports/${id}/pdf`,
};

export { ApiError };
