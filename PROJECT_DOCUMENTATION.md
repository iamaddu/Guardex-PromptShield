# PromptShield Architecture and Workflow

## Overview
PromptShield is a frontend/backend web application for LLM security testing. It provides a dashboard for registering AI chatbot/LLM targets, managing attack payloads, creating security assessments, running execution pipelines, reviewing findings, generating reports, and viewing analytics.

The application includes a complete authentication system with login, registration, JWT-based access tokens, and role-based access control (admin, security_analyst, viewer) implemented across the frontend and backend.

---

## Frontend Architecture

### Technologies
- React 19
- Vite
- TypeScript
- React Router v6
- Tailwind CSS (via `tailwind.config.ts`)

### Entry point
- `src/main.tsx`
  - Mounts the React application into the DOM.

### Routing
- `src/app/routes.tsx`
  - Defines the app router using `createBrowserRouter`.
  - Uses `AppLayout` as the main wrapper.
  - Current routes:
    - `/` → `DashboardPage`
    - `/assessments` → `AssessmentsPage`
    - `/targets` → `TargetsPage`
    - `/payload-library` → `PayloadLibraryPage`
    - `/executions` → `ExecutionsPage`
    - `/analytics` → `AnalyticsPage`
    - `/reports` → `ReportsPage`
    - `/settings` → `SettingsPage`

### Layout
- `src/components/layout/AppLayout.tsx`
  - Contains sidebar, topbar, and page content area.
- `src/components/layout/Sidebar.tsx`
  - Renders main navigation items.
- `src/components/layout/Topbar.tsx`
  - Displays top navigation and app controls.

### Shared UI components
- `src/components/ui/*`
  - `badge.tsx`
  - `button.tsx`
  - `card.tsx`
  - `dialog.tsx`
  - `input.tsx`
  - `progress.tsx`
  - `select.tsx`
  - `textarea.tsx`
  - `tooltip.tsx`
  - `scroll-area.tsx`
  - `separator.tsx`
  - `skeleton.tsx`
  - `toggle-group.tsx`

These reusable components provide consistent UI behavior across feature pages.

### Feature structure
Frontend features are organized under `src/features/`.
Key feature folders include:
- `src/features/targets/`
- `src/features/assessments/`
- `src/features/payload-library/`
- `src/features/execution/`
- `src/features/reports/`
- `src/features/analytics/`
- `src/features/settings/`

Each contains its own pages, components, types, and API integration logic.

### API client
- `src/lib/api/client.ts`
  - Centralized JSON API wrapper.
  - Uses `VITE_API_BASE_URL` from environment.
  - Serializes request body as JSON.
  - Parses response JSON.
  - Throws `ApiError` for non-2xx responses.

This file is the single entrypoint for backend API communication.

---

## Backend Architecture

### Technologies
- FastAPI
- Pydantic
- Pydantic Settings
- Playwright for browser automation / execution simulation
- ReportLab for PDF report generation
- Pytest for tests

### Entry point
- `backend/app/main.py`
  - Creates FastAPI app.
  - Configures CORS from environment.
  - Registers exception handlers.
  - Mounts `api_router` under `/api/v1`.
  - Defines root health endpoint `/`.

### Configuration
- `backend/app/core/config.py`
  - Reads `.env` via Pydantic settings.
  - Defines application metadata.
  - Defines API prefix and CORS origins.
  - Includes logging settings.
  - Includes execution engine settings.

### API router
- `backend/app/api/routes/api_v1.py`
  - Aggregates all feature routers.
  - Includes:
    - `health.router`
    - `targets.router`
    - `payloads.router`
    - `assessments.router`
    - `executions.router`
    - `findings.router`
    - `reports.router`
    - `analytics.router`

### Exception handling
- `backend/app/core/exceptions.py`
  - Registers global exception handlers for FastAPI.
  - Normalizes error response payloads.

### Data models
- `backend/app/models/*.py`
  - Domain models for:
    - Target
    - Payload
    - Assessment
    - Execution
    - Finding
    - Report

### Schemas
- `backend/app/schemas/*.py`
  - Pydantic models for request/response validation.
  - Ensure API contracts are strongly typed.

### Services
- `backend/app/services/*.py`
  - Business logic and data handling.
  - Feature service modules include:
    - `target_service.py`
    - `payload_service.py`
    - `assessment_service.py`
    - `execution_service.py`
    - `report_service.py`
    - `analytics_service.py`
    - `browser_service.py`

### Execution pipeline
- Implemented in `backend/app/services/execution_service.py`
  - Runs assessment executions.
  - Uses browser automation services.
  - Generates findings using rule-based logic.
  - Saves execution results.

### Findings and report generation
- Findings are produced by backend analysis engines.
- Reports are generated in PDF via `backend/app/services/report_pdf_builder.py`.

---

## API and workflow

### General flow
1. Frontend triggers API requests through `src/lib/api/client.ts`.
2. Requests are sent to `VITE_API_BASE_URL + path`.
3. Backend routes validate requests with Pydantic schemas.
4. Service layer performs feature logic and returns data.
5. Backend returns JSON responses.
6. Frontend renders updated pages and state.

### Main routes and pages
- `/` → Dashboard overview
- `/assessments` → Create, edit, and review security assessments
- `/targets` → Register chatbot / LLM targets
- `/payload-library` → Manage payload prompts used in assessments
- `/executions` → Observe execution runs and statuses
- `/analytics` → View charts and aggregated security data
- `/reports` → Generate and review assessment reports
- `/settings` → Application configuration settings

### Backend API prefix
All API endpoints are mounted under:
- `/api/v1`

Example endpoint forms:
- `POST /api/v1/targets`
- `GET /api/v1/payloads`
- `POST /api/v1/assessments`
- `POST /api/v1/executions`
- `GET /api/v1/reports`

---

---

## Authentication (Implemented)

Authentication, user registration, and role-based access control are implemented across the frontend and backend.

- Frontend:
  - Login and registration user interfaces live under `src/features/auth/` and include pages/components for `Login` and `Register`.
  - Client-side auth utilities are available in `src/lib/auth.ts` and manage token storage and logout.
  - `src/lib/api/client.ts` attaches `Authorization: Bearer <token>` when a token is present so protected endpoints are accessed transparently.
  - UI components and pages incorporate role-aware rendering (e.g. admin-only controls are hidden unless the current user's `role` is `admin`).

- Backend:
  - JWT-based authentication is implemented (token creation and verification) using `python-jose`.
  - Passwords are hashed using `passlib[bcrypt]` and verified on login.
  - Auth endpoints are available under `/api/v1/auth` and include:
    - `POST /api/v1/auth/register` — create a user and return an access token.
    - `POST /api/v1/auth/login` — authenticate and receive an access token.
    - `GET /api/v1/auth/me` — returns the authenticated user's profile.
  - Role-based access control uses dependency injections (e.g. `get_current_user`, `require_role`) to restrict endpoints to `admin`, `security_analyst`, or `viewer` roles.

- Tests:
  - Backend tests cover authentication flows and protected endpoint access. Frontend tests cover login/register UI flows and token handling where present.

This project ships with a complete authentication and role-based access system suitable for secured deployments.

## Development notes
- Frontend uses `package.json` dependencies including React, React Router, Tailwind, and Radix UI primitives.
- Backend uses `requirements.txt` with FastAPI, Uvicorn, Pydantic, Playwright, and ReportLab.
- Authentication-related backend dependencies include `python-jose`, `bcrypt`, and `passlib[bcrypt]` (installed in the project virtualenv).
- The `.env` file should define `BACKEND_CORS_ORIGINS`, `VITE_API_BASE_URL`, and these auth variables:
  - `JWT_SECRET_KEY` — secret key used to sign access tokens.
  - `ACCESS_TOKEN_EXPIRE_MINUTES` — token expiry timeframe.

Security recommendation: keep `JWT_SECRET_KEY` secret (use an environment secrets manager for production) and run the API over HTTPS.

---

## How to run

### Frontend
```bash
npm install
npm run dev
```

### Backend
```bash
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Tests
```bash
cd backend
pytest -q
```
