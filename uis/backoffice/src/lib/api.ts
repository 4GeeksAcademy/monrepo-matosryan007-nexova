// Single API layer for the backoffice. Every request is async, typed and
// cancellable (AbortSignal). The base URL comes from VITE_API_URL; when unset,
// requests go to the same origin and the Vite dev server proxies /api.
import type { AnalysisResult } from './types';
import type { CountryCode, NewSupplier, Supplier, SupplierCategory, SupplierStatus } from './supplierTypes';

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
      else if (Array.isArray(body?.detail)) {
        // FastAPI/pydantic validation errors (422): one line per problem.
        message = body.detail
          .map((d: { loc?: unknown[]; msg?: string }) => {
            const field = d.loc?.filter((x) => x !== 'body').join(' > ');
            return field ? `${field}: ${d.msg}` : d.msg;
          })
          .join('; ');
      }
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

// ---- Supplier directory ----
export interface SupplierFilters {
  country?: CountryCode;
  category?: SupplierCategory;
  status?: SupplierStatus;
}

const JSON_HEADERS = { 'Content-Type': 'application/json' };

/** Uses the country / category search endpoints; any remaining filter is applied here. */
export async function listSuppliers(filters: SupplierFilters, signal?: AbortSignal): Promise<Supplier[]> {
  const { country, category, status } = filters;
  const qs = status ? `?status=${status}` : '';
  const path = country
    ? `/api/suppliers/country/${country}${qs}`
    : category
      ? `/api/suppliers/category/${category}${qs}`
      : `/api/suppliers${qs}`;
  const rows: Supplier[] = await (await request(path, { signal })).json();
  return country && category ? rows.filter((s) => s.categories.includes(category)) : rows;
}

export async function createSupplier(body: NewSupplier, signal?: AbortSignal): Promise<Supplier> {
  const res = await request('/api/suppliers', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return res.json();
}

export async function updateSupplierRate(id: number, monthly_rate: number, signal?: AbortSignal): Promise<Supplier> {
  const res = await request(`/api/suppliers/${id}/rate`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ monthly_rate }), signal,
  });
  return res.json();
}

export async function updateSupplierStatus(id: number, status: SupplierStatus, signal?: AbortSignal): Promise<Supplier> {
  const res = await request(`/api/suppliers/${id}/status`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ status }), signal,
  });
  return res.json();
}
