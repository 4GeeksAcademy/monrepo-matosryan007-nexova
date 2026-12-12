// Single API layer for the backoffice. Every request is async, typed and
// cancellable (AbortSignal). The base URL comes from NEXT_PUBLIC_BACKOFFICE_API_URL; when
// unset, requests go to the same origin and next.config.ts rewrites them to FastAPI.
import type { AnalysisResult } from './types';
import type { CountryCode, NewSupplier, Supplier, SupplierCategory, SupplierStatus } from './supplierTypes';
import type { Incident, IncidentFilters, IncidentStatus, IncidentSummary, NewIncident } from './incidentTypes';

const BASE_URL = process.env.NEXT_PUBLIC_BACKOFFICE_API_URL ?? '';

const TOKEN_KEY = 'nexova_access_token';
const AUTH_EVENT = 'nexova-auth-change';

export const getAccessToken = () => window.localStorage.getItem(TOKEN_KEY);
export const setAccessToken = (token: string) => { window.localStorage.setItem(TOKEN_KEY, token); window.dispatchEvent(new Event(AUTH_EVENT)); };
export const clearAccessToken = () => { window.localStorage.removeItem(TOKEN_KEY); window.dispatchEvent(new Event(AUTH_EVENT)); };

/** useSyncExternalStore subscription: fires on sign-in/out here and in other tabs. */
export function subscribeToAuth(callback: () => void): () => void {
  window.addEventListener(AUTH_EVENT, callback);
  window.addEventListener('storage', callback);
  return () => { window.removeEventListener(AUTH_EVENT, callback); window.removeEventListener('storage', callback); };
}

export class ApiError extends Error {
  status: number;
  /** Per-field messages when the API says which field is wrong (incident endpoints, 400). */
  fieldErrors: Record<string, string>;
  constructor(message: string, status: number, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
}

async function request(path: string, init: RequestInit): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getAccessToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') throw err;
    throw new ApiError('Could not reach the analysis service. Is it running?', 0);
  }
  // An expired or invalid token on a protected call ends the session: the token is cleared, which
  // makes the app shell redirect to /login. The login call itself is excluded (401 = bad credentials).
  if (res.status === 401 && path !== '/auth/login') clearAccessToken();
  if (!res.ok) {
    let message = `The service returned an error (${res.status}).`;
    const fieldErrors: Record<string, string> = {};
    try {
      const body = await res.json();
      if (Array.isArray(body?.errors)) {
        // Incident endpoints: { message, errors: [{ field, message }] } in plain language.
        for (const e of body.errors as { field?: string; message?: string }[]) {
          if (e.field && e.message && !(e.field in fieldErrors)) fieldErrors[e.field] = e.message;
        }
        if (typeof body.message === 'string') message = body.message;
      } else if (typeof body?.message === 'string') message = body.message;
      else if (typeof body?.detail === 'string') message = body.detail;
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
    throw new ApiError(message, res.status, fieldErrors);
  }
  return res;
}

export interface RegistrationBody {
  email: string;
  password: string;
  role?: 'user' | 'manager' | 'admin';
  name?: string;
  phone?: string;
  address?: string;
}

export async function register(body: RegistrationBody): Promise<{ id: number }> {
  const res = await request('/users', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body),
  });
  return res.json();
}

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username: email, password });
  const res = await request('/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: form,
  });
  const data = await res.json() as { access_token: string };
  setAccessToken(data.access_token);
  return data.access_token;
}

// ---- Password reset / change ----
const postJson = (path: string, body: unknown) =>
  request(path, { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body) });

/** Always resolves with the same server message, whether or not the address has an account. */
export async function forgotPassword(email: string): Promise<string> {
  return (await (await postJson('/auth/forgot-password', { email })).json()).message;
}

export async function resetPassword(token: string, newPassword: string): Promise<string> {
  return (await (await postJson('/auth/reset-password', { token, new_password: newPassword })).json()).message;
}

/** Needs a signed-in user (Bearer token). A wrong current password is a 400, not a session-ending 401.
 *  The server retires every older token, so the fresh one it returns replaces the stored token. */
export async function changePassword(currentPassword: string, newPassword: string): Promise<string> {
  const data = await (await postJson('/auth/change-password', { current_password: currentPassword, new_password: newPassword })).json();
  setAccessToken(data.access_token);
  return data.message;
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

// ---- Incident manager ----
export async function createIncident(body: NewIncident, signal?: AbortSignal): Promise<Incident> {
  const res = await request('/api/incidents', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return res.json();
}

export async function listIncidents(filters: IncidentFilters, signal?: AbortSignal): Promise<Incident[]> {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value) qs.set(key, value);
  const res = await request(`/api/incidents${qs.size ? `?${qs}` : ''}`, { signal });
  return res.json();
}

export async function updateIncidentStatus(id: number, status: IncidentStatus, signal?: AbortSignal): Promise<Incident> {
  const res = await request(`/api/incidents/${id}/status`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ status }), signal,
  });
  return res.json();
}

export async function getIncidentSummary(signal?: AbortSignal): Promise<IncidentSummary> {
  return (await request('/api/incidents/summary', { signal })).json();
}

// ---- Account ----
export interface Profile {
  id?: number;
  user_id?: number;
  name?: string | null;
  phone?: string | null;
  address?: string | null;
}

export interface Me {
  email: string;
  role: 'admin' | 'manager' | 'user';
  profile: Profile | null;
}

export async function getMe(signal?: AbortSignal): Promise<Me> {
  return (await request('/auth/me', { signal })).json();
}

export type ProfileFields = Pick<Profile, 'name' | 'phone' | 'address'>;

export async function updateMyProfile(body: ProfileFields, signal?: AbortSignal): Promise<Profile> {
  const res = await request('/profiles/me', {
    method: 'PUT', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return res.json();
}
