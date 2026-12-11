# Nexova Backend Architecture Proposal

## 1. Project Context

The project is an architecture proposal for Nexova Solutions, based on the existing 4Geeks Academy monorepo fork.

Nexova's business areas include:
- Marketing and Communications
- Sales and Business Development
- Human Resources (internal)
- Talent Selection Operations (core business)
- Corporate Training
- Customer Support (outsourced service)
- Technology and Infrastructure
- Executive Direction

The proposed backend should support these business areas while keeping the architecture understandable, maintainable, and suitable for the company's current scale.

**Important assignment constraint:** The architecture proposal should use technologies and concepts covered in the course. Do not introduce additional frameworks or technologies without checking whether they are within scope.

## 2. Recommended Architecture

### Modular Monolith with Layered Architecture

We recommend starting with a **modular monolith**, organized using a **layered architecture** and grouped by business domain.

This means:

- One centralized FastAPI application.
- One backend application and deployment initially.
- Separate internal modules for each business domain.
- Clear separation between API handling, business logic, database access, and external integrations.

A modular monolith is a good starting point because Nexova needs a centralized backend, but its business areas have different responsibilities.

We do not currently have enough justification to introduce microservices. Multiple independently deployed services would add operational complexity without a demonstrated need.

The modular structure should make future changes possible without requiring us to split the application prematurely.

### Why This Fits Nexova

- **Small technology team:** the CTO's team has 6 people and deployments are manual. One application and one deployment is something they can operate; several services are not.
- **Shared data needs:** eight departments need overlapping information (the CEO's dashboard reads from all of them). A single backend with clear module boundaries makes that simple without duplicating data.
- **No telemetry today:** with one application, central logging and metrics can be added in one place from day one.
- **Legacy landscape:** HubSpot, Zendesk, Google Workspace and the old ATS must be integrated, not replaced. One integration layer contains that complexity.
- **Room to grow:** domains already talk through service interfaces, so a module can be extracted later if a real need appears.

### Proposed Design Principles

1. **Organize by business domain, not by screen.** One module per department.
2. **Thin routers.** Routes validate and delegate; they hold no business rules.
3. **Services own business rules.** Decisions live in one place per domain.
4. **A domain owns its data.** Other domains reach it only through its service.
5. **Isolate external systems.** Every external system and AI agent sits behind an adapter.
6. **Explainable AI.** Any score or ranking is returned with its reasons.
7. **Observability and access control from day one.** Logging, authentication, roles and audit records are built in, not added later.
8. **Grow incrementally.** Start with `talent_selection`, add domains as needs become clear.

## 3. Business Domain Organization

The backend should be organized around business responsibilities rather than frontend screens.

Proposed domains, one per department in `BRIEFING.md`:

| Domain | Department (manager) | Responsibilities |
|---|---|---|
| `marketing` | Marketing and Communications (Carmen Ruiz) | Website content, conversion and traffic metrics, AI-assisted content pipeline. |
| `sales` | Sales and Business Development (Marcos Ibáñez) | Prospects, deals, outreach sequences, inactivity alerts, proposal suggestions. Syncs with HubSpot. |
| `hr` | Human Resources (Patricia Solís) | Employees, leave and absences, onboarding checklists, performance reviews, HR KPIs, policy Q&A. |
| `talent_selection` | Talent Selection Operations (Javier Almeida) | Candidates, vacancies, pipeline status, CV scoring and ranking, candidate search, status communications. Core business. |
| `training` | Corporate Training (Elena Vargas) | Catalogue, enrolments, recommendations, learner progress, advisory. |
| `customer_support` | Customer Support (Roberto Díaz) | Tickets, knowledge base, SLA tracking, sentiment, first-line chatbot. |
| `technology` | Technology and Infrastructure (Sergio Molina) | Telemetry, logs, monitoring alerts, engineering documentation Q&A. |
| `executive` | Executive Direction (Laura Mendoza) | Read-only cross-department KPIs replacing the weekly PDF reports. |

`executive` is different from the others: it owns no operational data. It reads aggregated figures that the other domains expose through their service interfaces, so it never touches another domain's tables directly (see Database Strategy).

Each domain should contain the components it needs, such as routers, services, schemas, and models.

The goal is to keep domain-specific functionality together and avoid mixing unrelated business responsibilities.

### Shared Platform Domains

Some capabilities are needed by every department and belong to none of them. They are kept in shared platform modules that business domains depend on; platform modules never depend on a business domain.

| Platform module | Responsibility |
|---|---|
| `auth` | Authentication, users and roles; per-domain authorization checks. |
| `audit` | Records who did what and when for sensitive actions. |
| `notifications` | One way to send emails and alerts, through the Google Workspace adapter. |
| `core` | Configuration, central logging, metrics hooks, error handling. |
| `integrations` | Adapters for HubSpot, Zendesk, Google Workspace, the legacy ATS and AI agents. |

The `technology` business domain (monitoring, alerts, engineering Q&A) uses these modules but is a department, not a platform module.

### Repository fit (verified against the actual monorepo)

Repo rules (`AGENTS.md`, `memory-bank/techContext.md`, `services/README.md`): APIs live only in `services/`, one subfolder per service, and the template specifies a **single centralised FastAPI app**. Never create a parallel API tree. Proposed layout:

```
services/
  README.md                  # add: objective, tech, how to run
  nexova-api/                # the single modular monolith
    README.md
    app/
      main.py                # creates FastAPI app, CORS, include_router(...)
      core/                  # config (env), logging, metrics hooks, error handling
      platform/              # shared platform modules
        auth/                #   users, roles, authorization
        audit/               #   audit records
        notifications/       #   emails and alerts
      db/                    # session/engine, shared base model
      domains/
        marketing/           # each domain: router.py service.py repository.py schemas.py models.py
        sales/
        hr/
        talent_selection/
        training/
        customer_support/
        technology/
        executive/           # read-only; aggregates via other domains' services
      integrations/          # hubspot, zendesk, google_workspace, legacy_ats, ai_agents
    tests/
```

Existing consumers and neighbours:
- `uis/web` (Next.js App Router: public site, `/backoffice`, `/tracker`) is the frontend of this API.
- `uis/web` (Next.js, Milestone 3) predates the convention and currently talks to the external 4Geeks tracker API, not to Nexova's backend.
- `src/` holds Milestone 2 TypeScript domain models; Pydantic schemas should mirror them (candidate status `received/in_progress/selected/discarded`, stages `pending/review/personal_interview/technical_interview/offer_presented`) so UIs and API share vocabulary.
- Product AI lives in `agents/`, `skills/`, `mcps/`. `.agents/` is developer tooling only, not product.

### Briefing constraints the architecture must honour

- **Explainable AI:** CV scoring/ranking returns the reasons behind each score.
- **SLA:** support automation is designed against the 24h committed SLA (48h average today).
- **Observability from day one:** no telemetry exists today; log centrally and expose metrics hooks (`core/`).
- **AI placement:** router → service → `integrations/ai_agents` adapter that invokes the product agents. No AI logic inside routes.

## 4. Layer Responsibilities

We have discussed four layers:

### Router Layer

The router layer receives HTTP requests and exposes API endpoints.

It:
- Defines API routes.
- Receives request data.
- Uses schemas to validate and structure incoming and outgoing data.
- Calls the appropriate service.

Routers should not contain complex business rules or directly manage database operations.

### Service Layer

The service layer contains the business logic.

It:
- Applies business rules.
- Coordinates operations.
- Determines what should happen when a request is received.
- Calls repositories or integrations when necessary.

Example: When an employee submits a vacation request, the service checks whether the employee is allowed to take the requested days.

### Repository Layer

The repository layer handles database operations.

It:
- Retrieves information.
- Saves new records.
- Updates existing records.
- Deletes records when appropriate.

The repository communicates with the database, keeping database details separate from business rules in the service layer.

**Key distinction:**
- The database is where information is stored.
- The repository is the application component responsible for accessing that stored information.

This separation makes the application easier to maintain if database access or storage details change.

### Integration Layer

The integration layer handles communication with external systems and services.

Nexova's real external systems are HubSpot, legacy Zendesk, Google Workspace and a 2010s home-built ATS. The architecture must integrate with these, not assume replacement. Example: when a manager approves a vacation request, the service decides a notification is needed and an integration adapter sends it through Google Workspace.

This keeps external-system details separate from Nexova's internal business logic.

## 5. Schemas, Models, and Configuration

These concepts support the architecture but are not separate business layers.

### Pydantic Schemas

Schemas define the structure and validation of data exchanged through the API.

For example, a vacation request schema carries the employee, start date, end date and reason.

### Database Models

Database models describe how information is represented and persisted. The same vacation request is stored with a database ID, the employee relationship, a status and a creation timestamp.

Schemas and database models serve different purposes and should not be confused.

### Configuration

Configuration should be centralized rather than scattered throughout the application.

It can manage settings such as:
- Database connection information.
- Environment settings.
- Allowed frontend origins for CORS.
- Secret configuration values.

Environment-specific values should not be hardcoded into application logic.

## 6. FastAPI Route Organization

FastAPI routers should be grouped by business domain.

Possible examples:

| Router | Example endpoints |
|---|---|
| HR | `GET /employees` |
| HR | `POST /leave-requests` |
| HR | `PATCH /leave-requests/{id}/status` |
| Talent Selection | `GET /candidates` |
| Talent Selection | `POST /applications` |
| Marketing | `GET /metrics/conversions` |
| Sales | `GET /deals` |
| Sales | `GET /deals/alerts/inactive` |
| Technology | `GET /monitoring/alerts` |
| Executive | `GET /dashboard/summary` |
| Customer Support | `GET /tickets` |
| Customer Support | `POST /tickets` |
| Training | `GET /courses` |
| Training | `POST /courses` |

These are illustrative routes, not a finalized API specification.

The important principle is that related endpoints belong together in the same domain router.

FastAPI supports splitting routes into separate files using `APIRouter` and including them in the main application. Each domain exposes one router, and `app/main.py` includes them all (illustrative):

```python
# app/domains/hr/router.py
from fastapi import APIRouter
router = APIRouter(prefix="/hr", tags=["hr"])

@router.get("/employees")
def list_employees(): ...      # calls hr.service, no business logic here

# app/main.py
from fastapi import FastAPI
from app.domains.hr.router import router as hr_router
# ...one import per domain

app = FastAPI(title="Nexova API")
app.include_router(hr_router)
# app.include_router(talent_selection_router), and so on
```

Resulting paths are grouped by domain, e.g. `/hr/employees`, `/talent_selection/candidates`, `/customer_support/tickets`, so the table above lists the endpoint within each domain prefix.

Official reference:
https://fastapi.tiangolo.com/tutorial/bigger-applications/

## 7. Frontend and Backend Separation

The frontend and backend should remain separate applications, even though their code lives in the same monorepo.

The frontend:
- Handles presentation and user interaction.
- Sends HTTP requests to the backend.
- Displays information returned by the API.

The backend:
- Handles business logic.
- Validates incoming data.
- Enforces authentication and authorization.
- Manages database access.
- Communicates with external services.

Multiple frontend applications, such as employee, manager, or recruitment interfaces, could use the same centralized backend.

### CORS

Because the frontend and backend may run on different origins, the backend must configure CORS to allow requests from the intended frontend origins.

Production configuration should allow only the origins that need access.

### Environment Variables

Environment variables should hold environment-specific configuration.

Examples:
- `NEXT_PUBLIC_BACKOFFICE_API_URL` (optional) / `FASTAPI_URL` (server-side): the backoffice calls the same origin and `next.config.ts` rewrites to FastAPI; the first overrides the browser base URL, the second the rewrite target (default `http://127.0.0.1:8000`).
- `NEXT_PUBLIC_API_URL`: API base URL for `uis/web` (Next.js). Today it points to the external 4Geeks tracker API; it would switch to the Nexova API only if the tracker is migrated.
- `DATABASE_URL`: backend database connection.
- `SECRET_KEY`: backend secret configuration.

Secrets must not be exposed in frontend code or committed to the repository. Anything prefixed `NEXT_PUBLIC_` is shipped to the browser, so it may only hold the public API URL, never a secret. `.env*` files are git-ignored.

### Separate applications in one monorepo

- **HTTP only:** frontends reach the backend over HTTP and never import backend code.
- **Independent builds:** each app has its own `package.json` (frontends) or Python environment (`services/nexova-api`) and its own run and build commands; the root `src/` TypeScript checks do not cover them.
- **Shared vocabulary:** types shared across frontends can live in `packages/shared`; the API's Pydantic schemas are the source of truth for the contract.
- **Local development:** the API and each frontend run on different ports, which is why CORS must list each frontend origin.
- **Change together:** a contract change and its frontend updates can ship in one pull request, a benefit of the monorepo.

## 8. Database Strategy

The initial recommendation is to use one shared database, with clear logical separation between business domains.

Each domain should own and manage its own data.

A domain should not directly manipulate another domain's internal data. Communication between domains should happen through clearly defined interfaces or services.

Separate databases for each domain are not necessary at this stage. They could be considered later if there is a concrete technical or operational reason.

### How domains talk to each other

Each domain's repository is private to that domain. If `executive` needs the number of open tickets, it calls a function on the `customer_support` service (for example `get_backlog_summary()`), never a query on the tickets table. The same applies everywhere else. This keeps ownership clear and makes a later extraction possible, because the calls already go through a defined interface.

## 9. Data and Integration Strategy

**Own data.** A request flows router → service → repository → database. Only a domain's own repository touches its tables.

**Other domains.** Through the other domain's service functions (see above), not its tables or repository.

**External systems.** Each external system gets one adapter in `integrations/`:

| Adapter | System | Used by | Purpose |
|---|---|---|---|
| `hubspot` | HubSpot CRM | `sales`, `marketing` | Sync deals and prospects. Only 40% of the sales team updates the CRM today, so the API must not depend on it being complete. |
| `zendesk` | Legacy Zendesk | `customer_support` | Read existing tickets while the legacy tool remains. |
| `google_workspace` | Google Workspace | `hr`, `talent_selection` | Notifications and candidate emails. |
| `legacy_ats` | 2010s home-built ATS | `talent_selection` | Read existing candidate records. |
| `ai_agents` | Product agents (`agents/`, `skills/`, `mcps/`) | several | See section 10. |

Rules: services call adapters, routers never do; adapters hide vendor details and return Nexova's own schemas; every adapter can be replaced or faked in tests. The architecture integrates with these systems and does not assume replacing them.

## 10. AI and Workflow Considerations

AI is treated as one more integration, not as code inside routes.

| Use case | Domain | How it fits |
|---|---|---|
| CV scoring and ranking | `talent_selection` | The service sends the CV and vacancy to the AI adapter and stores the returned score **and its reasons** (explainability is a briefing requirement). |
| Candidate search ("B2B sales, C1 English") | `talent_selection` | A search endpoint whose service delegates retrieval to an AI adapter. |
| First-line support chatbot, sentiment analysis | `customer_support` | The service calls the adapter, tracks the 24h SLA, and escalates to a human when confidence is low. |
| HR policy assistant | `hr` | The service passes the question to the adapter and returns the answer with its source. |
| Training recommendations | `training` | The service builds the client profile and asks the adapter for suggestions. |
| Candidate status emails | `talent_selection` | Triggered by a status change in the service, sent through the Google Workspace adapter. |

Pattern: **router → service → `integrations/ai_agents` → product agent in `agents/`**. Routers stay thin, AI behaviour can change without touching endpoints, and the service decides what happens with the result. Slow AI work should not block the request (see the FastAPI background tasks reference). No new technology is introduced here; the concrete agent tooling is decided in the `agents/` work.

## 11. Observability and Governance

Proportional to a company that currently has **no telemetry at all**:

- **Logging:** one logging setup in `core/`, using Python's standard `logging`, with a request id on each log line. Every domain logs through it.
- **Error handling:** a central exception handler returns consistent error responses; internal details are logged, not exposed.
- **Metrics hooks:** request counts, error rates and latency exposed from day one so the `technology` domain can build alerts and dashboards.
- **Access control:** the backend authenticates users and checks roles per domain (for example only HR sees employee data, support agents only their tickets), implemented as FastAPI dependencies. The exact authentication scheme is to be confirmed against the course scope.
- **Auditability:** sensitive actions (leave approval, candidate status change, CV score decisions) record who, what and when. Candidate and employee data is personal data and should be handled accordingly.
- **Secrets:** only in environment variables, never committed.

## 12. Risks and Points of Attention

### 1. Organizing by UI instead of domain
Duplicates business logic and couples interfaces to the backend. Mitigation: one module per department.

### 2. Putting business logic in FastAPI routes
Hard to maintain and test. Mitigation: rules live in services.

### 3. Coupling domain logic to external systems
If services call HubSpot, Zendesk or the legacy ATS directly, a vendor change or an incomplete record (only 40% of sales updates HubSpot) breaks business rules. Mitigation: all external systems and AI agents sit behind adapters in `integrations/` that return Nexova's own schemas and tolerate missing data.

### 4. Deferring access control and auditability
Separating frontend and backend does not protect data by itself, and HR and candidate data is personal. Adding authentication, roles and audit records later means rewriting every endpoint. Mitigation: the `auth` and `audit` platform modules exist from Phase 1, and every router uses them.

### 5. Over-engineering too early
Microservices or extra infrastructure add cost without demonstrated need. Mitigation: modular monolith, domains added incrementally, starting with `talent_selection`.

### 6. Domains reaching into each other's data
Erodes module boundaries and blocks later extraction. Mitigation: cross-domain calls only through services, checked in code review.

### 7. Unexplainable AI results
A score without reasons cannot be defended to clients or candidates. Mitigation: store the reasons with every score.

## 13. Phased Evolution

- **Phase 1:** Build the centralized modular backend in `services/nexova-api/`: `core/` and the `auth`, `audit` and `notifications` platform modules, then `talent_selection`, then other domains by business priority, with `uis/backoffice` as the main frontend.
- **Phase 2:** Improve integrations (HubSpot, Zendesk, ATS, Google Workspace) and AI capabilities as needs become clearer; build `executive` and `technology` dashboards once other domains expose data.
- **Phase 3:** Consider extracting an independently deployable service only for a concrete reason (for example AI workloads needing different scaling). Because domains already communicate through service interfaces, extraction would be a contained change.

## 14. Final Recommendation

Build **one FastAPI modular monolith** in `services/nexova-api/`, with one domain module per department in the briefing, four layers (router, service, repository, integration), one shared database with domain ownership of data, and AI and external systems behind integration adapters. It matches the repo's rules (single centralised FastAPI app under `services/`), addresses the briefing's problems (no telemetry, disconnected tools, manual reporting) without unnecessary complexity, and leaves room to evolve.

**Open decisions to confirm:** database engine, authentication scheme (both subject to course scope), and whether the tracker later moves under `uis/backoffice`.

## 15. References

- FastAPI, Bigger Applications (APIRouter): https://fastapi.tiangolo.com/tutorial/bigger-applications/
- FastAPI, CORS: https://fastapi.tiangolo.com/tutorial/cors/
- FastAPI, Handling Errors: https://fastapi.tiangolo.com/tutorial/handling-errors/
- FastAPI, Dependencies: https://fastapi.tiangolo.com/tutorial/dependencies/
- FastAPI, Security: https://fastapi.tiangolo.com/tutorial/security/
- FastAPI, Settings and Environment Variables: https://fastapi.tiangolo.com/advanced/settings/
- FastAPI, Background Tasks: https://fastapi.tiangolo.com/tutorial/background-tasks/
- Pydantic documentation: https://docs.pydantic.dev/
- Repository: `BRIEFING.md`, `memory-bank/techContext.md`, `AGENTS.md`, `services/README.md`
