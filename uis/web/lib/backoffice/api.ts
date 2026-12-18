// Single API layer for the backoffice. Every request is async, typed and
// cancellable (AbortSignal). The base URL comes from NEXT_PUBLIC_BACKOFFICE_API_URL; when
// unset, requests go to the same origin and next.config.ts rewrites them to FastAPI.
import { ApiError, errorFromResponse, isAbort, networkError, readJson } from '../errors';
import type { AnalysisResult } from './types';
import type { CountryCode, NewSupplier, Supplier, SupplierCategory, SupplierStatus } from './supplierTypes';
import type { Incident, IncidentFilters, IncidentStatus, IncidentSummary, NewIncident } from './incidentTypes';

const BASE_URL = process.env.NEXT_PUBLIC_BACKOFFICE_API_URL ?? '';

const TOKEN_KEY = 'nexova_access_token';
const AUTH_EVENT = 'nexova-auth-change';

// localStorage can throw (blocked storage, private modes). The token then lives in memory for this tab, so
// sign-in still works and the app never crashes on a SecurityError.
let memoryToken: string | null = null;

export const getAccessToken = (): string | null => {
  try { return window.localStorage.getItem(TOKEN_KEY); } catch { return memoryToken; }
};
export const setAccessToken = (token: string) => {
  memoryToken = token;
  try { window.localStorage.setItem(TOKEN_KEY, token); } catch { /* memory fallback above */ }
  window.dispatchEvent(new Event(AUTH_EVENT));
};
export const clearAccessToken = () => {
  memoryToken = null;
  try { window.localStorage.removeItem(TOKEN_KEY); } catch { /* nothing stored */ }
  window.dispatchEvent(new Event(AUTH_EVENT));
};

/** useSyncExternalStore subscription: fires on sign-in/out here and in other tabs. */
export function subscribeToAuth(callback: () => void): () => void {
  window.addEventListener(AUTH_EVENT, callback);
  window.addEventListener('storage', callback);
  return () => { window.removeEventListener(AUTH_EVENT, callback); window.removeEventListener('storage', callback); };
}

export { ApiError };

export async function request(path: string, init: RequestInit): Promise<Response> {
  const headers = new Headers(init.headers);
  const token = getAccessToken();
  if (token) headers.set('Authorization', `Bearer ${token}`);
  let res: Response;
  try {
    res = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  } catch (err) {
    if (isAbort(err)) throw err;
    throw networkError();
  }
  // An expired or invalid token on a protected call ends the session: the token is cleared, which
  // makes the app shell redirect to /login. The login call itself is excluded (401 = bad credentials).
  const sessionEnded = res.status === 401 && path !== '/auth/login';
  if (sessionEnded) clearAccessToken();
  if (!res.ok) throw await errorFromResponse(res, sessionEnded);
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
  return readJson(res);
}

export async function login(email: string, password: string): Promise<string> {
  const form = new URLSearchParams({ username: email, password });
  const res = await request('/auth/login', {
    method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded' }, body: form,
  });
  const data = await readJson<{ access_token: string }>(res);
  setAccessToken(data.access_token);
  return data.access_token;
}

// ---- Password reset / change ----
const postJson = (path: string, body: unknown) =>
  request(path, { method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body) });

/** Always resolves with the same server message, whether or not the address has an account. */
export async function forgotPassword(email: string): Promise<string> {
  return (await readJson<{ message: string }>(await postJson('/auth/forgot-password', { email }))).message;
}

export async function resetPassword(token: string, newPassword: string): Promise<string> {
  return (await readJson<{ message: string }>(await postJson('/auth/reset-password', { token, new_password: newPassword }))).message;
}

/** Needs a signed-in user (Bearer token). A wrong current password is a 400, not a session-ending 401.
 *  The server retires every older token, so the fresh one it returns replaces the stored token. */
export async function changePassword(currentPassword: string, newPassword: string): Promise<string> {
  const data = await readJson<{ message: string; access_token: string }>(await postJson('/auth/change-password', { current_password: currentPassword, new_password: newPassword }));
  setAccessToken(data.access_token);
  return data.message;
}

export async function analyzeIncidents(file: File, signal?: AbortSignal): Promise<AnalysisResult> {
  const form = new FormData();
  form.append('file', file);
  const res = await request('/api/incidents/analyze', { method: 'POST', body: form, signal });
  return readJson(res);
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
  const rows = await readJson<Supplier[]>(await request(path, { signal }));
  return country && category ? rows.filter((s) => s.categories.includes(category)) : rows;
}

export async function createSupplier(body: NewSupplier, signal?: AbortSignal): Promise<Supplier> {
  const res = await request('/api/suppliers', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return readJson(res);
}

export async function updateSupplierRate(id: number, monthly_rate: number, signal?: AbortSignal): Promise<Supplier> {
  const res = await request(`/api/suppliers/${id}/rate`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ monthly_rate }), signal,
  });
  return readJson(res);
}

export async function updateSupplierStatus(id: number, status: SupplierStatus, signal?: AbortSignal): Promise<Supplier> {
  const res = await request(`/api/suppliers/${id}/status`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ status }), signal,
  });
  return readJson(res);
}

// ---- Incident manager ----
export async function createIncident(body: NewIncident, signal?: AbortSignal): Promise<Incident> {
  const res = await request('/api/incidents', {
    method: 'POST', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return readJson(res);
}

export async function listIncidents(filters: IncidentFilters, signal?: AbortSignal): Promise<Incident[]> {
  const qs = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) if (value) qs.set(key, value);
  const res = await request(`/api/incidents${qs.size ? `?${qs}` : ''}`, { signal });
  return readJson(res);
}

export async function updateIncidentStatus(id: number, status: IncidentStatus, signal?: AbortSignal): Promise<Incident> {
  const res = await request(`/api/incidents/${id}/status`, {
    method: 'PATCH', headers: JSON_HEADERS, body: JSON.stringify({ status }), signal,
  });
  return readJson(res);
}

export async function getIncidentSummary(signal?: AbortSignal): Promise<IncidentSummary> {
  return readJson(await request('/api/incidents/summary', { signal }));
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
  return readJson(await request('/auth/me', { signal }));
}

export type ProfileFields = Pick<Profile, 'name' | 'phone' | 'address'>;

export async function updateMyProfile(body: ProfileFields, signal?: AbortSignal): Promise<Profile> {
  const res = await request('/profiles/me', {
    method: 'PUT', headers: JSON_HEADERS, body: JSON.stringify(body), signal,
  });
  return readJson(res);
}
