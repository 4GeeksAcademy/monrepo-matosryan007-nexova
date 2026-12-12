import { ApiError, describeError, errorFromResponse, isAbort, networkError, readJson } from "./errors";
import type { Candidate, CandidateInput, ListResponse, Note } from "./types";

const BASE = (
  process.env.NEXT_PUBLIC_API_URL || "https://playground.4geeks.com/tracker/api/v1"
).replace(/\/$/, "");

export { ApiError, describeError };

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, {
      ...init,
      headers: { "Content-Type": "application/json", ...init?.headers },
    });
  } catch (e) {
    if (isAbort(e)) throw e;
    throw networkError();
  }
  if (!res.ok) throw await errorFromResponse(res);
  if (res.status === 204) return undefined as T;
  return readJson<T>(res);
}

export interface ListParams {
  status?: string;
  stage?: string;
  search?: string;
  page?: number;
  limit?: number;
}

export function listCandidates(p: ListParams, signal?: AbortSignal) {
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(p)) if (v) q.set(k, String(v));
  return request<ListResponse>(`/records?${q}`, { signal });
}

export const getCandidate = (id: string, signal?: AbortSignal) =>
  request<Candidate>(`/records/${id}`, { signal });

export const createCandidate = (input: CandidateInput) =>
  request<Candidate>("/records", { method: "POST", body: JSON.stringify(input) });

export const replaceCandidate = (id: string, input: CandidateInput) =>
  request<Candidate>(`/records/${id}`, { method: "PUT", body: JSON.stringify(input) });

export const patchCandidate = (id: string, body: { status?: string; stage?: string }) =>
  request<Candidate>(`/records/${id}`, { method: "PATCH", body: JSON.stringify(body) });

export const listNotes = (id: string, signal?: AbortSignal) =>
  request<Note[] | { data: Note[] }>(`/records/${id}/notes`, { signal }).then((r) =>
    Array.isArray(r) ? r : r.data,
  );

export const addNote = (id: string, content: string) =>
  request<Note>(`/records/${id}/notes`, { method: "POST", body: JSON.stringify({ content }) });

export const deleteNote = (id: string, noteId: string) =>
  request<void>(`/records/${id}/notes/${noteId}`, { method: "DELETE" });
