# Nexova Backend Architecture — Progress Summary and Implementation Handoff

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

`executive` is different from the others: it owns no operational data. It reads aggregated figures that the other domains expose through their service interfaces, so it never touches another domain's tables directly (see Database Strategy). Likewise, `technology` owns platform concerns that the shared `core/` package (logging, config) builds on.

Each domain should contain the components it needs, such as routers, services, schemas, and models.

The goal is to keep domain-specific functionality together and avoid mixing unrelated business responsibilities.

### Repository fit (verified against the actual monorepo)

Repo rules (`AGENTS.md`, `memory-bank/techContext.md`, `services/README.md`): APIs live only in `services/`, one subfolder per service, and the template specifies a **single centralised FastAPI app**. Never create a parallel API tree. Proposed layout:

```
services/
  README.md                  # add: objective, tech, how to run
  nexova-api/                # the single modular monolith
    README.md
    app/
      main.py                # creates FastAPI app, CORS, include_router(...)
      core/                  # config (env), logging, error handling, auth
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
- `uis/website` (Vite + React 19, public site) and `uis/backoffice` (internal app, **not yet created**) are the frontends of this API.
- `uis/talent-pipeline-tracker` (Next.js, Milestone 3) predates the convention and currently talks to the external 4Geeks tracker API, not to Nexova's backend.
- `src/` holds Milestone 2 TypeScript domain models; Pydantic schemas should mirror them (candidate status `received/in_progress/selected/discarded`, stages `pending/review/personal_interview/technical_interview/offer_presented`) so UIs and API share vocabulary.
- Product AI lives in `agents/`, `skills/`, `mcps/`. `.agents/` is developer tooling only, not product.

### Briefing constraints the architecture must honour

- **Explainable AI:** CV scoring/ranking returns the reasons behind each score.
- **SLA:** support automation is designed against the 24h committed SLA (48h average today).
- **Eight departments, eight domains:** every department in the briefing maps to one domain module; add domains incrementally (talent_selection first, as the core business) rather than all at once.
- **Observability from day one:** no telemetry exists today; log centrally and expose metrics hooks (`core/`).
- **AI placement:** router → service → `integrations/ai_agents` adapter that invokes the product agents. No AI logic inside routes.

### Open decisions

- Database engine is not specified in the repo or course scope; confirm before naming one.
- Whether the tracker later moves under `uis/backoffice`.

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

The service decides that a notification needs to be sent. The integration layer handles communication with the email provider.

This keeps external-system details separate from Nexova's internal business logic.

## 5. Schemas, Models, and Configuration

These concepts support the architecture but are not separate business layers.

### Pydantic Schemas

Schemas define the structure and validation of data exchanged through the API.

For example, a vacation request might contain:
- Employee ID
- Start date
- End date
- Reason

### Database Models

Database models describe how information is represented and persisted in the database.

They may include fields such as:
- Database ID
- Employee relationship
- Request status
- Creation timestamp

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

FastAPI supports splitting routes into separate files using `APIRouter` and including them in the main application.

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
- `VITE_API_URL`: API base URL for the Vite apps (`uis/website`, future `uis/backoffice`).
- `NEXT_PUBLIC_API_URL`: API base URL for `uis/talent-pipeline-tracker` (Next.js). Today it points to the external 4Geeks tracker API; it would switch to the Nexova API only if the tracker is migrated.
- `DATABASE_URL`: backend database connection.
- `SECRET_KEY`: backend secret configuration.

Secrets must not be exposed in frontend code or committed to the repository.

## 8. Database Strategy

The initial recommendation is to use one shared database, with clear logical separation between business domains.

Each domain should own and manage its own data.

A domain should not directly manipulate another domain's internal data. Communication between domains should happen through clearly defined interfaces or services.

Separate databases for each domain are not necessary at this stage. They could be considered later if there is a concrete technical or operational reason.

## 9. Risks Identified So Far

At least two concrete risks must be included in the final proposal.

Risks already discussed:

1. **Organizing by frontend screen instead of business domain:** This can duplicate business logic and create unnecessary coupling between interfaces and backend functionality.

2. **Putting business logic inside FastAPI routes:** This makes routes difficult to maintain and test. Business rules should belong in the service layer.

3. **Over-engineering too early:** Introducing microservices or unnecessary infrastructure increases complexity without a demonstrated business need.

4. **Weak access control:** Separating frontend and backend does not automatically protect sensitive data. The backend must enforce authentication and authorization.

## 10. Next Steps

We have discussed the core architecture, but the proposal is not yet complete.

Continue with these steps:

### Step 1 — Finalize the Backend Folder Structure

Create a proposed folder tree that reflects:
- The main FastAPI application.
- Domain modules.
- Routers.
- Services.
- Schemas.
- Database models and repositories.
- Shared configuration and infrastructure.

The repository has been inspected; the tree under "Repository fit" (section 3) follows its conventions. Review it with the developer before finalizing.

### Step 2 — Complete the Layer Responsibilities

Write concise descriptions of:
- Router layer.
- Service layer.
- Repository layer.
- Integration layer.

Make sure the responsibilities are distinct and avoid unnecessary technical detail.

### Step 3 — Complete the FastAPI Route Examples

Provide representative endpoints for each business domain and explain how routers are included in the main FastAPI application.

### Step 4 — Complete Frontend/Backend Separation

Document:
- HTTP API communication.
- CORS.
- Environment variables.
- The implications of having separate applications inside one monorepo.

### Step 5 — Data and Integration Strategy

Explain how domains access their own data, how they communicate with other domains, and how external systems are integrated.

### Step 6 — AI and Workflow Considerations

Review the company's potential AI-related use cases, such as:
- CV screening and candidate ranking.
- Customer support automation.
- HR assistance.

Explain how these capabilities could interact with the backend without putting AI-specific logic directly into API routes.

Do not introduce additional technologies beyond the assignment's scope.

### Step 7 — Observability and Governance

Consider basic application logging, error handling, access control, and auditability.

Keep the recommendations proportional to the current project.

### Step 8 — Phased Evolution

Explain how the architecture could evolve:

- **Phase 1:** Build the centralized modular backend.
- **Phase 2:** Improve integrations and domain capabilities as needs become clearer.
- **Phase 3:** Consider extracting independently deployable services only if concrete requirements justify it.

### Step 9 — Finalize the Proposal and References

Ensure the final Markdown document includes:
- Purpose.
- Context summary.
- Recommended architecture and justification.
- Design principles.
- Module and folder structure.
- Layer responsibilities.
- FastAPI route organization.
- Frontend/backend separation.
- Data and integration strategy.
- AI and workflow considerations.
- Observability and governance.
- Risks and points of attention.
- Phased evolution recommendation.
- Final recommendation.
- References.

Use authoritative documentation, particularly the official FastAPI documentation, and cite sources explicitly.

## 11. Important Working Instructions for the VS Code Agent

The user wants to understand and be able to defend the architectural decisions, not simply receive generated code or documentation.

Therefore:

- Work incrementally.
- Explain concepts in plain language.
- Discuss one architectural decision at a time.
- Ask for confirmation before moving to the next major decision.
- Inspect the existing repository before proposing concrete file changes.
- Do not implement backend functionality unless explicitly requested.
- Keep the main assignment deliverable in mind: `docs/ARCHITECTURE_PROPOSAL.md`.
- Do not assume that the architecture proposal requires a working backend.
- Avoid introducing technologies outside the course curriculum.

**Current status:** The architectural direction and the four main backend layers are understood. The next immediate task is to finalize the proposed folder structure based on the actual repository.