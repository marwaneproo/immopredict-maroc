# ImmoPredict Maroc — API Documentation

Base URL: `/api/v1` (Interactive OpenAPI docs available at `/docs`).

## Authentication (`/auth`)
- `POST /auth/register` — Creates user account, assigns `FREE` plan (3 estimates/mo), sets `access_token`, `refresh_token`, and `csrf_token` cookies, and returns JWT + user profile.
- `POST /auth/login` — Rate-limited login; sets cookies & returns JWT.
- `POST /auth/refresh` — Rotates `refresh_token` cookie and issues a fresh access token.
- `POST /auth/logout` — Revokes active refresh session and clears cookies.
- `POST /auth/verify-email` — Verifies email using token.
- `POST /auth/password-reset/request` & `POST /auth/password-reset/confirm` — Token-based password reset.
- `GET /auth/me`, `PATCH /auth/me`, `POST /auth/change-password`, `DELETE /auth/me` — Profile and account lifecycle.

> Cookie-authenticated state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`) require matching `X-CSRF-Token` header and `csrf_token` cookie.

## Predictions (`/predictions`)
- `GET /predictions/dashboard` — User KPIs, active subscription quota, estimation activity, and recent estimates.
- `POST /predictions` — Validates inputs, atomically checks and increments monthly quota, runs the CatBoost pipeline, and persists the estimate.
- `GET /predictions` — Search & filter user estimates (`search`, `ville`, `date_from`, `date_to`). Free tier history is capped by plan config.
- `GET /predictions/{id}`, `DELETE /predictions/{id}` — Strict user-isolated access.
- `POST /predictions/saved`, `GET /predictions/saved/list`, `DELETE /predictions/saved/{saved_id}` — Saved property bookmarks.

## Market Intelligence (`/market`)
- `GET /market/public-coverage` — Public dataset coverage & verified model metrics for the landing page.
- `GET /market/metadata` — Cities, neighborhoods per city (`quartiers_par_ville`), property types, standings, model version.
- `GET /market/analytics` — Filtered market analysis (`ville`, `quartier`, `type_bien`, `standing`, `annee`, `min_price`, `max_price`, `min_surface`, `max_surface`).

## Reports (`/reports`)
- `GET /reports` — List user-generated PDF reports.
- `POST /reports/{prediction_id}/pdf` — Generates & streams a ReportLab PDF valuation report (requires `pdf_export` plan entitlement).

## Subscriptions, Billing & Webhooks (`/billing`, `/webhooks`)
- `GET /billing/plans` — Public active plans.
- `GET /billing/subscription` — User's active subscription and monthly quota usage.
- `POST /billing/checkout` — Initiates payment checkout (`sandbox`, `payzone`, or `cmi`).
- `POST /billing/subscription/cancel` — Schedules cancellation at period end.
- `GET /billing/payments`, `GET /billing/invoices` — User billing records.
- `POST /webhooks/payments/{provider}` — Verifies cryptographic webhook signatures (`X-Sandbox-Signature`, `X-Payzone-Signature`, or CMI SHA-512 `HASH`) and enforces idempotency before activating subscriptions.

## Administration (`/admin`, `ADMIN` role required)
- `GET /admin/overview` — Platform KPIs, ML health, recent audit logs.
- `GET /admin/users`, `PATCH /admin/users/{id}/status` — Search users, suspend/reactivate.
- `GET /admin/plans`, `PATCH /admin/plans/{id}` — Configure plan pricing (centimes MAD), quotas, and features.
- `GET /admin/payments`, `POST /admin/payments/{id}/refund` — Monitor and refund payments.
- `GET /admin/settings`, `PUT /admin/settings/{key}` — Manage application settings.
- `GET /admin/audit-logs`, `GET /admin/ml-health` — Audit trail & ML artifact inspection.
