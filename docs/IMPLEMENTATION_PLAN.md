# ImmoPredict Maroc — Implementation Plan

## Phase 0 — Existing Project Audit [COMPLETED]
- Inspect `legacy/` files, `data/data_national_immobilier.csv` (36,973 rows, 24 columns), and `models/immo_artifacts.pkl`.
- Verify CatBoost prediction pipeline and identify `category_encoders==2.11.2` unpickling attribute compatibility issue.
- Benchmark `models/immo_artifacts.pkl` against full dataset (`R² = 0.9769`, `MAPE = 8.71%`).
- Research Moroccan payment gateways (CMI, Payzone, Stripe availability).
- Produce `docs/ARCHITECTURE.md`, `docs/IMPLEMENTATION_PLAN.md`, `.gitignore`, `.env.example`.

## Phase 1 — Architecture & FastAPI Backend
- Set up `backend/app/` package structure, `pydantic-settings` config, SQLAlchemy models, and Alembic migrations.
- Seed default roles (`USER`, `ADMIN`), configurable plans (`FREE`, `PRO`, `BUSINESS`), and application settings.
- Implement `ArtifactRegistry` (SHA-256 check + compatibility shim) & `PredictionService` (exact 14-feature pipeline).
- Implement Authentication (register, login, logout, refresh token rotation, email verification token flow, password reset token flow, profile edit, account deletion, CSRF & rate limiting).
- Implement Market Analytics endpoints backed by `data_national_immobilier.csv`.
- Write and execute Phase 1 pytest suite (auth, RBAC, prediction pipeline, validation, market analytics).

## Phase 2 — Frontend & Design System
- Initialize Vite + React 18 + TypeScript + Tailwind CSS + React Router + TanStack Query + Recharts + Lucide Icons + React Hook Form + Zod.
- Implement brand design system (`#2563EB`, `#0F172A`, `#F8FAFC`, `#FFFFFF`, `#059669`, `#F59E0B`, `#E2E8F0`).
- Build responsive public commercial landing page with real data coverage & real interactive preview.
- Build Auth pages (Login, Register, Verify Email, Forgot/Reset Password).
- Build authenticated SaaS Shell (Sidebar, Topbar, ProtectedRoute, AdminRoute) and Overview Dashboard backed by real API data.

## Phase 3 — Core Product Features
- Build AI Property Estimator with dynamic city→neighborhood selection, validation, indicative range & score disclaimers, market comparison, save/copy/compare actions.
- Build Market Intelligence explorer with backend filters (city, neighborhood, property type, year, price range, surface area), aggregations, charts, and comparable listings.
- Build My Estimates, Saved Properties, Property Comparison, and Backend PDF Report generation (`reportlab`) with strict user data isolation.
- Write and run backend & frontend tests for Phase 3.

## Phase 4 — SaaS Monetization & Subscription Enforcement
- Implement atomic database-transactional monthly quota enforcement (`usage_records` + row locking / integrity checks) blocking FREE users at 3 estimates/month with upgrade prompt.
- Implement `PaymentProvider` abstraction (`PayzoneProvider`, `CMIProvider`, `SandboxTestProvider`).
- Implement Checkout initiation, signed Webhook receiver with signature verification + idempotency (`payment_webhook_events`), Invoices, Billing history, Subscription upgrade/downgrade/cancel/renewal.
- Build Subscription, Billing, and Checkout UI pages.
- Test full sandbox payment + webhook + quota enforcement flows.

## Phase 5 — Administration & Polish
- Implement Admin APIs (KPI overview, user search/suspend/reactivate, plan price/quota/feature config, subscription/payment monitoring, ML health & audit logs, app settings).
- Build Admin Dashboard UI + Settings + Help & Support pages.
- Test admin RBAC isolation and workflows.

## Phase 6 — Production Readiness, DevOps & QA
- Create `backend/Dockerfile`, `frontend/Dockerfile` (Nginx + reverse proxy), `docker-compose.yml` (PostgreSQL + Backend + Frontend), `.github/workflows/ci.yml`, `start_project.bat`.
- Write `docs/API_DOCUMENTATION.md`, `docs/PAYMENT_SETUP.md`, `docs/DEPLOYMENT.md`, `README.md`.
- Execute full backend pytest suite, frontend Vitest/unit tests + TypeScript & Vite production build, and end-to-end integration verification.
