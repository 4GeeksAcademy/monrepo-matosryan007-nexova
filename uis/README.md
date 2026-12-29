# `uis` folder

This folder contains **all projects with a user interface** for the cross-functional AI Engineering company project — for example: a public website, admin dashboard frontend, ecommerce UI, customer portals, Streamlit/Gradio app or other frontend-only tools.

The two main projects stored here are:

- **`website`** — the company's public-facing web presence.
- **`backoffice`** — the internal admin application. This is the ideal place to develop multiple solutions within a single project: authentication, people management, operations management, internal communication, and other back-office capabilities.

Organize `uis/` by **different concerns** — each subfolder covers a distinct area of the company (for example, public web vs internal operations) and includes its own technical and functional documentation.

- **Main purpose**: to centralize in a single place all frontend applications that support the company's use cases.
- **Recommendation**: document in this file (or in sub-READMEs) the applications you add, their objective, the technology used, and how to run them.

> _Estas instrucciones también están disponibles en [español](./README.es.md)._

> **Current state:** `uis/web` is the single Next.js app (public site, `/backoffice`, `/tracker`). See [`MIGRATION.md`](../MIGRATION.md).

## Deploying on Render
[`render.yaml`](../render.yaml) defines both `nexova-api` and `nexova-web`. After merging to `main`, sync the Blueprint in the Render dashboard, set `FASTAPI_URL` (the `nexova-api` URL) on `nexova-web` and `APP_BASE_URL` (the `nexova-web` URL) on `nexova-api`, then redeploy. Custom domains are added on `nexova-web` under Settings.

## Deploying `uis/web` on Vercel (alternative)
1. Import the GitHub repo in Vercel. Set **Root Directory** to `uis/web` and keep "Include source files outside of the Root Directory" **enabled** (the app imports `../../src` through the `@m2/*` alias). Framework preset: Next.js; build command `npm run build`.
2. Environment variables (Production and Preview):
   - `FASTAPI_URL`: public HTTPS URL of the FastAPI service. `next.config.ts` rewrites `/auth/*`, `/users`, `/profiles/*`, `/api/*`, `/inventory/*` and `/suppliers*` to it at build time, so **redeploy after changing it**. Browser calls stay same-origin, so no CORS setup is needed.
   - `NEXT_PUBLIC_API_URL`: the external 4Geeks tracker API (as in local `.env.local`).
3. FastAPI is **not** hosted on Vercel: TinyDB writes JSON files and Vercel's filesystem is read-only/ephemeral, so accounts would vanish. Host it on a service with a persistent disk (Render, Railway, Fly) and set there: `JWT_SECRET_KEY`, `APP_BASE_URL` (the Vercel URL, used in reset-password emails), `RESEND_API_KEY`, `EMAIL_FROM`, `DATABASE_URL` (Supabase Postgres, for `/inventory`), `AUTH_DB_PATH` / `SUPPLIERS_DB_PATH` (on the persistent disk). `DATABASE_URL` also holds the incidents and the inventory.
