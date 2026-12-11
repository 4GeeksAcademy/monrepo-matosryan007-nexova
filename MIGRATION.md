# Next.js migration

All UI code now lives in one Next.js (App Router) + React + TypeScript app: `uis/web` (renamed from `uis/talent-pipeline-tracker`).

## Route map

| Route | Source |
| --- | --- |
| `/`, `/application` | Old `uis/website` (EN). Root layout `app/(en)/layout.tsx` |
| `/es`, `/es/application` | Old `uis/website` (ES). Root layout `app/es/layout.tsx` (`<html lang="es">`) |
| `/tracker` | Existing candidate tracker. Root layout `app/tracker/layout.tsx` (Geist fonts, light/dark) |
| `/backoffice`, `/backoffice/support/incident-analysis`, `/backoffice/operations/suppliers` | Old `uis/backoffice` (was `/`, `/support/...`, `/operations/...`). Root layout `app/backoffice/layout.tsx` |
| `/utilities` | Milestone 2 demo (old `src/index.html` + `src/demo.ts`), now a React page. It imports the M2 utilities from the root `src/` through the `@m2/*` alias; `next.config.ts` sets `turbopack.root` to the repo root for that |
| `/robots.txt` | `app/robots.ts` (was `public/robots.txt`) |

## What was removed
`uis/website` and `uis/backoffice` (Vite, `index.html`, `main.tsx`, `App.tsx`, React Router, `vite.config.ts`), and the vanilla JS `legacy/validation.js` and `navigation.js`
(replaced by `lib/public/talentValidation.ts` + React state, and `components/public/MobileMenu.tsx`).

## API
FastAPI stays in Python (`services/api`, TinyDB). `next.config.ts` rewrites `/api/*`, `/auth/*`, `/users`, `/profiles/*`, `/suppliers` to `FASTAPI_URL` (default `http://127.0.0.1:8000`), replacing the Vite dev proxy. Request/response shapes are unchanged.

## Auth
Unchanged: Bearer token in `localStorage` (`nexova_access_token`), client-side gate in `components/backoffice/BackofficeShell.tsx`. `middleware.ts` / cookies are deferred.

## Env
- `NEXT_PUBLIC_API_URL`: external 4Geeks tracker API (tracker only).
- `FASTAPI_URL`: rewrite target for the backoffice API (server-side, optional).
- `NEXT_PUBLIC_BACKOFFICE_API_URL`: optional browser-side override; leave unset to use the rewrites. (The Vite apps used `VITE_API_URL`; it was not reused because `NEXT_PUBLIC_API_URL` already points to a different API.)
- `JWT_SECRET_KEY`, `ACCESS_TOKEN_EXPIRE_MINUTES`: FastAPI, as before.

## Still pending
- `uis/web/eslint.config.mjs` is Next's lint config (the only `.mjs` left).
- Middleware/cookie auth; real database.
