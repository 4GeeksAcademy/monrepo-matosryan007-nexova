import { ApiError, MESSAGES, describeError, errorFromResponse, readJson } from '@/lib/errors';

// jsdom has no fetch Response, and the code under test only uses `status` and `json()`.
// A body of `undefined` stands for a reply that is not JSON (a proxy error page, an empty body).
const reply = (status: number, body?: unknown) =>
  ({
    status,
    json: async () => {
      if (body === undefined) throw new SyntaxError("Unexpected token '<'");
      return body;
    },
  }) as unknown as Response;

describe('errorFromResponse (response parser for failed requests)', () => {
  it('happy path: shows the plain-text message our API wrote for a 4xx', async () => {
    const err = await errorFromResponse(reply(400, { detail: 'Current password is incorrect.' }));
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toBe('Current password is incorrect.');
    expect(err.status).toBe(400);
    expect(err.retryable).toBe(false);
  });

  it('edge: reads per-field errors from FastAPI 422 bodies and the incident endpoints', async () => {
    const fastapi = await errorFromResponse(reply(422, { detail: [{ loc: ['body', 'monthly_rate'], msg: 'must be > 0' }] }));
    expect(fastapi.fieldErrors).toEqual({ monthly_rate: 'must be > 0' });
    expect(fastapi.message).toContain('Monthly rate: must be > 0');

    const incident = await errorFromResponse(reply(400, { message: 'Check the form', errors: [{ field: 'title', message: 'Required' }] }));
    expect(incident.fieldErrors).toEqual({ title: 'Required' });
    expect(incident.message).toBe('Check the form');
  });

  it('failure mode: never shows server text for a 5xx, and survives a body that is not JSON', async () => {
    const serverFault = await errorFromResponse(reply(500, { detail: 'Traceback: secret stack' }));
    expect(serverFault.message).toBe(MESSAGES.server);
    expect(serverFault.retryable).toBe(true);

    const proxyPage = await errorFromResponse(reply(404));
    expect(proxyPage.message).toBe(MESSAGES.rejected);
  });

  it('failure mode: a 401 on a protected call is reported as an expired session', async () => {
    const err = await errorFromResponse(reply(401, { detail: 'whatever' }), true);
    expect(err.message).toBe(MESSAGES.expired);
  });
});

describe('readJson (response parser for successful requests)', () => {
  it('happy path: returns the parsed body', async () => {
    await expect(readJson<{ ok: boolean }>(reply(200, { ok: true }))).resolves.toEqual({ ok: true });
  });

  it('failure mode: an unreadable body becomes a safe ApiError, not a SyntaxError', async () => {
    const failure = readJson(reply(200));
    await expect(failure).rejects.toBeInstanceOf(ApiError);
    await expect(readJson(reply(200))).rejects.toMatchObject({ message: MESSAGES.unexpected });
  });
});

describe('describeError', () => {
  it('happy path: returns the safe message of an ApiError', () => {
    expect(describeError(new ApiError('Nope, try X', 400), 'fallback')).toBe('Nope, try X');
  });

  it('failure mode: any other thrown value gets the fallback, never its own text', () => {
    expect(describeError(new TypeError("Unexpected token '<'"), 'fallback')).toBe('fallback');
    expect(describeError('boom', 'fallback')).toBe('fallback');
    expect(describeError(undefined, 'fallback')).toBe('fallback');
  });
});
