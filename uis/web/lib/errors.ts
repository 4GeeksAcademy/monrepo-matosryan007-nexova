// One error-handling policy for every API layer in the web app (see .agents/rules/error-handling.md).
//
//  * Every failed request becomes an ApiError whose `message` is ALREADY safe to show a person:
//    plain language, no status codes, no stack traces, no parser text such as "Unexpected token '<'".
//  * 5xx and unreadable answers never show server text. 4xx shows the server's message only when it
//    is a plain string our API wrote (e.g. "Current password is incorrect.").
//  * Components never read `err.message` from an unknown error. They call describeError(), which
//    returns the message of an ApiError and a fixed fallback for everything else.

export class ApiError extends Error {
  status: number;
  /** Per-field messages when the API says which field is wrong. */
  fieldErrors: Record<string, string>;
  constructor(message: string, status = 0, fieldErrors: Record<string, string> = {}) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.fieldErrors = fieldErrors;
  }
  /** Worth offering "Try again": the server was unreachable or failed, so the same request may work later. */
  get retryable(): boolean {
    return this.status === 0 || this.status >= 500;
  }
}

export const MESSAGES = {
  network: "We couldn't reach the server. Check your connection and try again.",
  server: 'Something went wrong on our side. Please try again in a moment.',
  unexpected: 'We got an unexpected answer from the server. Please try again.',
  expired: 'Your session has expired. Please sign in again.',
  rejected: "The request couldn't be completed. Please check what you entered and try again.",
  check: 'Please check what you entered and try again.',
} as const;

export const isAbort = (e: unknown): boolean => e instanceof DOMException && e.name === 'AbortError';

export const networkError = () => new ApiError(MESSAGES.network, 0);

/** The text to show for any caught value: an ApiError's safe message, otherwise the given fallback. */
export function describeError(err: unknown, fallback: string): string {
  return err instanceof ApiError ? err.message : fallback;
}

const humanize = (field: string) => {
  const text = field.replace(/_/g, ' ');
  return text.charAt(0).toUpperCase() + text.slice(1);
};

interface ParsedBody { text?: string; fields: Record<string, string> }

/** Understands every error body our backends send; anything else yields nothing (never throws). */
function parseErrorBody(body: unknown): ParsedBody {
  const fields: Record<string, string> = {};
  if (typeof body !== 'object' || body === null) return { fields };
  const b = body as Record<string, unknown>;
  // Incident endpoints and the generic 500: { message, errors?: [{ field, message }] }
  if (Array.isArray(b.errors)) {
    for (const e of b.errors as { field?: unknown; message?: unknown }[]) {
      if (typeof e.field === 'string' && typeof e.message === 'string' && !(e.field in fields)) fields[e.field] = e.message;
    }
  }
  if (typeof b.message === 'string') return { text: b.message, fields };
  // FastAPI: { detail: "text" } or, for validation (422), { detail: [{ loc, msg }] }
  if (typeof b.detail === 'string') return { text: b.detail, fields };
  if (Array.isArray(b.detail)) {
    for (const d of b.detail as { loc?: unknown[]; msg?: unknown }[]) {
      const field = Array.isArray(d.loc) ? String(d.loc[d.loc.length - 1]) : '';
      if (field && typeof d.msg === 'string' && !(field in fields)) fields[field] = d.msg;
    }
    const first = Object.entries(fields)[0];
    return { text: first ? `${MESSAGES.check} ${humanize(first[0])}: ${first[1]}.` : MESSAGES.check, fields };
  }
  // The external tracker API: { error: "text", details?: { field: "text" } }
  if (typeof b.error === 'string') {
    const details = typeof b.details === 'object' && b.details !== null ? Object.values(b.details).filter((v) => typeof v === 'string') : [];
    return { text: details.length ? `${b.error}: ${details.join('; ')}` : b.error, fields };
  }
  return { fields };
}

/** Turn a non-OK response into an ApiError. `sessionEnded`: a 401 on a protected call (the token is invalid). */
export async function errorFromResponse(res: Response, sessionEnded = false): Promise<ApiError> {
  if (sessionEnded) return new ApiError(MESSAGES.expired, res.status);
  let parsed: ParsedBody = { fields: {} };
  try {
    parsed = parseErrorBody(await res.json());
  } catch {
    // The body is not JSON (a proxy page, an empty reply): the status alone decides the message below.
  }
  if (res.status >= 500) return new ApiError(MESSAGES.server, res.status); // never show server text for failures on its side
  return new ApiError(parsed.text ?? MESSAGES.rejected, res.status, parsed.fields);
}

/** res.json() for a successful response; an unreadable body becomes an ApiError, not a SyntaxError. */
export async function readJson<T>(res: Response): Promise<T> {
  try {
    return (await res.json()) as T;
  } catch {
    throw new ApiError(MESSAGES.unexpected, res.status);
  }
}
