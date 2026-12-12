---
scope: file-pattern
globs: ["uis/**", "services/**", "scripts/**", "packages/**"]
---

# Rule: Error handling

**Scope:** file-pattern: applies when editing code under `uis/`, `services/`, `scripts/` or `packages/`.

One policy for every layer. The goal: a person never sees technical text, an operator always finds the cause in the logs, and a script never fails silently.

## Everywhere
1. **Catch the specific operation, not the function.** Wrap the one call that can fail (`fetch`, `res.json()`, file or database I/O, a parser) and catch the exceptions it really raises. No bare `except:` and no `except Exception` outside the global handlers.
2. **Never swallow.** A `catch` either recovers (returns a defined fallback and says why in a comment), converts to a safe error, or re-raises. Empty `catch {}` and `except: pass` are not allowed.
3. **Never leak.** Messages, logs and responses never contain secrets, tokens, reset links, full email addresses, submitted values (passwords, customer emails), file contents, connection strings or internal paths. Log the *kind* of failure, not the data (`type(err).__name__`, status code, a masked address).

## Backend (`services/`)
- **Validation errors:** incident endpoints answer `400 {"message", "errors": [{"field", "message"}]}` in plain language; every other route answers `422 {"detail": [{"loc","msg","type"}]}` **without** `input`/`ctx`. Both come from `errors.py`.
- **Unhandled exceptions:** a single global handler returns `500 {"message": <generic>}` and logs the traceback server-side. Do not build error responses by hand for unexpected failures.
- **Expected failures** raise `HTTPException` with a plain-language `detail` string (404 unknown id, 400 bad input or forbidden transition, 401 bad or expired token, 409 conflict).
- **Misconfiguration is 503, not 401.** A missing `JWT_SECRET_KEY` logs an error and answers 503.
- **Storage:** open every TinyDB file through `storage.open_tinydb()`; a corrupt or unreadable file raises `StorageError` at startup (clean message, nothing left half-open). Stores skip and log a damaged record instead of failing a whole list. Multi-write operations undo the first write if the second fails.
- **Background work** (email) never raises into the response; it logs a masked address and the failure type.

## Frontend (`uis/web`)
- **One error type:** every API layer (`lib/api.ts`, `lib/backoffice/api.ts`) throws `ApiError` from `lib/errors.ts` with a *ready-to-show* message. 5xx, unreadable answers and network failures get fixed friendly texts; 4xx shows the server's string only when it is plain text our API wrote. Status codes and parser errors are never shown.
- **Components** call `describeError(err, "fallback")`. Never read `err.message` from an unknown error, and never `err instanceof Error ? err.message`.
- **Parse success bodies with `readJson()`**, not `res.json()`.
- **Every fetching component has three states:** loading, error with a way forward (retry, or a link to somewhere useful), and empty. A message alone is not an error state.
- **Optimistic updates revert** and tell the user when the request fails.
- **Boundaries:** each root layout area has an `error.tsx` using `components/ErrorFallback.tsx`; `app/global-error.tsx` is the last resort. Browser storage access is wrapped (it can throw).

## Scripts (`scripts/`, and CLI entry points such as `uv run seed`)
- Read and validate input **before** writing anything, so a bad file never leaves a half-loaded database.
- Catch the failures you can predict (missing file, bad encoding, parse error, missing columns, permissions, corrupt database) and print one plain line to **stderr**. Never a traceback, never row contents.
- **Exit codes:** `0` success, `1` runtime failure (I/O, database), `2` bad input file or usage, `3` `--strict` and some rows were rejected. Use `sys.exit(main())`; a script that hit a critical error must not exit 0.
- Re-running after a failure must be safe (idempotent).

## Checklist before committing code that can fail
- [ ] The risky call is wrapped narrowly, with a specific exception type.
- [ ] The user-facing message is plain language and offers a next step.
- [ ] The log line names what failed and does not contain data.
- [ ] A test (or a manual check) triggers the failure path.
