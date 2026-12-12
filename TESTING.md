# Testing

Two suites: **pytest** for the FastAPI backend (`services/api`) and **Jest** for the TypeScript logic of the web app (`uis/web`).

## Run

```bash
# Backend (from services/api)
uv run pytest

# Frontend (from uis/web, after `npm install`)
npx jest --coverage        # same as: npm run test:coverage
```

`uv run pytest` needs no environment variables: `tests/conftest.py` gives every test its own temporary databases and a test signing key, so the real `data/*.json` files are never touched. If `uv run` fails with "Access is denied" on `.venv` (OneDrive locking the folder), use `uv run --no-sync pytest`.

## What is covered

| Category | File | Covers |
| --- | --- | --- |
| Auth | `services/api/tests/test_auth_logic.py` | Every endpoint of `/auth`, `/users` and `/profiles` (13), plus the password and token helpers that guard them |
| Backoffice | `services/api/tests/test_backoffice_logic.py` | Two groups: **Suppliers** (8 endpoints) and **Incidents** (5 endpoints) |
| Frontend | `uis/web/__tests__/*.test.ts` | `validateTalent`, `commentsCounter` (validator, formatter), `errorFromResponse`, `readJson`, `describeError` (response parsers), `getAccessToken` / `setAccessToken` / `clearAccessToken` / `subscribeToAuth` (token storage) |

Each endpoint has at least one happy-path test, one edge-case test and one failure-mode test; each frontend function has at least one happy-path and one failure-mode test. The older files in `services/api/tests/` (analysis, CSV export, seeding, password reset, full HTTP flows) are kept as integration checks.

## How the new backend tests work

They test the **logic, not HTTP serialisation**. The endpoint functions are called directly with an in-memory TinyDB store, so there is no request parsing, JSON encoding or status line involved. A refused request appears as the `HTTPException` (with its `status_code`) or the pydantic `ValidationError` that the logic raises. Authorization is tested by passing the "current user" the way `Depends(get_current_user)` would.

## Notes

- Jest uses `next/jest`, so TypeScript is compiled the same way as in the app. The test environment is jsdom, which has no `fetch` `Response`; the tests pass a small stand-in with `status` and `json()`.
- `jest --coverage` writes to `uis/web/coverage/` (git-ignored). Coverage is measured on the three files under test; `lib/backoffice/api.ts` also holds the network calls, which are not unit-tested, so its percentage is low by design.
