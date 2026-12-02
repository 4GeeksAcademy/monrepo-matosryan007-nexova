// Single API layer for the backoffice. Every request is async, typed and
// cancellable (AbortSignal). The base URL comes from VITE_API_URL; when unset,
// requests go to the same origin and the Vite dev server proxies /api.
import type { AnalysisResult } from './types';

const BASE_URL = (import.meta.env.VITE_API_URL as string | undefined) ?? '';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request(path: string, init: RequestInit): Promise<Response> {
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, init);
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err;
    throw new ApiError('Could not reach the analysis service. Is it running?', 0);
  }
  if (!res.ok) {
    let message = `The service returned an error (${res.status}).`;
    try {
      const body = await res.json();
      if (typeof body?.detail === 'string') message = body.detail;
    } catch {
      /* keep generic message */
    }
    throw new ApiError(message, res.status);
  }
  return res;
}

export async function analyzeIncidents(file: File, signal?: AbortSignal): Promise<AnalysisResult> {
  const form = new FormData();
  form.append('file', file);
  const res = await request('/api/incidents/analyze', { method: 'POST', body: form, signal });
  return res.json();
}

export async function exportIncidentsCsv(result: AnalysisResult, signal?: AbortSignal): Promise<Blob> {
  const res = await request('/api/incidents/results/export', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(result),
    signal,
  });
  return res.blob();
}
