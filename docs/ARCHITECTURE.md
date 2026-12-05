# ImmoPredict Maroc — Architecture & Phase 0 Audit

## 1. Phase 0 Audit of the Existing Project

The original application (preserved intact in `legacy/`) is a Streamlit prototype (`app.py`, `config.py`, `utils/`) backed by a trained CatBoost model and a Moroccan real estate listings dataset.

### 1.1 Inspected Source Assets

| Asset | Role in Original App | Phase 0 Verification Findings |
|---|---|---|
| `legacy/app.py` | Entry point, 3 implemented pages + 4 placeholders | Dashboard, Estimation, and Model Comparison work; Market Analysis, XAI, Insights, and Map are placeholders. |
| `legacy/config.py` | Palette, tokens, city GPS coordinates, paths | `VILLES_COORDS` defined for 6 cities (Casablanca, Rabat, Marrakech, Fes, Tanger, Agadir). |
| `legacy/utils/prediction.py` | Pure Python ML feature engineering & `predire()` | Clean separation from Streamlit. Uses 14 ordered features, `TargetEncoder`, `OrdinalEncoder`, `CatBoostRegressor`, `np.expm1()`. |
| `legacy/utils/data_loader.py` | CSV & joblib loading with Streamlit cache | Coupled to `st.error`/`st.stop`. |
| `legacy/models/immo_artifacts.pkl` | Active model artifact (463,549 bytes; SHA-256 `069a99e037a4190ef58dbb1c650763edb3daec01822e6f7125d43c77957e42d6`) | Contains `model` (`CatBoostRegressor`), `te` (`TargetEncoder`), `oe` (`OrdinalEncoder`), `features` (14), `standing_order`, `villes` (6), `types` (4), `standings` (4), `quartiers_par_ville` (60 neighborhoods total). |
| `legacy/utils/immo_artifacts.pkl` | Unused duplicate artifact | Not loaded by `config.py`; left in `legacy/` only. |
| `data/data_national_immobilier.csv` | Listings dataset | Verified **36,973 rows × 24 columns**, covering **2020–2026**, **6 cities**, **60 neighborhoods** (15 in Casablanca, 10 each in Rabat, Tanger, Marrakech, Fes, Agadir), **4 property types** (`Appartement`, `Maison`, `Studio`, `Villa`), **4 standings** (`Economique`, `Moyen`, `Haut standing`, `Luxe`). Prices range from `190,000` MAD to `49,880,000` MAD (mean `4,345,856.11` MAD, median `2,320,000.00` MAD). |

### 1.2 Verified Model Pipeline & Compatibility Finding

- **Critical compatibility discovery**: `immo_artifacts.pkl` was serialized with an older version of `category_encoders`. Under `category_encoders==2.11.2`, calling `te.transform(X)` or `oe.transform(X)` raises `AttributeError` on attributes added in newer versions (`min_group_lumping_`, `composite_columns_`, `composite_members_`, `composite_cols`, `keep_components`, `use_all_cols`, `min_group_size`, `min_group_name`, `combine_min_nan_groups`, `index_start`).
- **Resolution**: Without modifying or retraining the original `.pkl` artifact, the backend ML loader verifies the artifact's SHA-256 digest before `joblib.load()` and applies a deterministic attribute-default compatibility shim to the unpickled `TargetEncoder`, its internal `ordinal_encoder`, and `OrdinalEncoder`.
- **Verified Full-Dataset Evaluation** (executed directly against `ml_artifacts/immo_artifacts.pkl` and `data/data_national_immobilier.csv` on all 36,973 rows):
  - `R²`: `0.9769` (notebook test-split documented claim: `0.9794`)
  - `MAE`: `388,209` MAD (documented: `339,565` MAD)
  - `RMSE`: `932,164` MAD (documented: `681,148` MAD)
  - `MAPE`: `8.71%` (documented: `8.85%`)
  - Log-space residual std: `0.1100` (10th/90th quantiles: `-0.1408` / `+0.1336`).
- **Methodological Disclaimers Preserved in SaaS**:
  1. The ±10% range (`prix * 0.90` to `prix * 1.10`) from `utils/prediction.py` is presented strictly as an **indicative price range (±10%)**, not a statistically validated confidence interval.
  2. The `0–100` quality score (`min(100, int(standing_num * 18 + amenities_score * 8 + 10))`) is presented strictly as an **indicative property score**, not an ML prediction.
  3. Market analytics clearly state that `data_national_immobilier.csv` represents **historical listing data (2020–2026)** rather than verified notarized transaction prices.

---

## 2. Target SaaS Architecture

```
┌───────────────────────────┐        HTTPS / JSON + Cookies         ┌───────────────────────────────────┐
│   Frontend (React + TS)   │ ◄───────────────────────────────────► │     Backend (FastAPI / Python)    │
│  Vite, Tailwind, Recharts │                                       │  Auth, RBAC, Billing, PDF, Admin  │
└───────────────────────────┘                                       └─────────┬──────────────┬──────────┘
                                                                              │              │
                                                                 SQLAlchemy   │              │  In-Process
                                                                 + Alembic    ▼              ▼  ML Service
                                                                   ┌──────────────┐  ┌──────────────────┐
                                                                   │  PostgreSQL  │  │ CatBoost + Enc.  │
                                                                   │ (normalized) │  │ + Dataset Cache  │
                                                                   └──────────────┘  └──────────────────┘
                                                                              ▲
                                                                              │ Verified HMAC/SHA Webhooks
                                                                   ┌──────────┴──────────┐
                                                                   │  Payment Providers  │
                                                                   │ Payzone / CMI /     │
                                                                   │ Signed Sandbox      │
                                                                   └─────────────────────┘
```

### 2.1 Backend Modules (`backend/app/`)

- `core/`: Settings (`pydantic-settings`), security (Argon2/bcrypt hashing, JWT access/refresh tokens, CSRF double-submit protection, rate limiting), database session management, centralized error handlers.
- `models/`: Normalized SQLAlchemy 2.0 ORM entities (`User`, `Role`, `RefreshSession`, `VerificationToken`, `Plan`, `Subscription`, `Payment`, `Invoice`, `PaymentWebhookEvent`, `UsageRecord`, `Prediction`, `SavedProperty`, `Report`, `AuditLog`, `ApplicationSetting`).
- `schemas/`: Pydantic v2 request/response contracts with strict bounds & enums.
- `ml/`: `ArtifactRegistry` (SHA-256 verified loading + `category_encoders` shim + dataset indexing) and `PredictionService` (exact 14-feature pipeline + comparable property stats).
- `services/` & `repositories/`: Clean domain services for Auth, Predictions + atomic quota enforcement, Market Analytics (cached aggregations & filters), Subscriptions & Billing, PDF Reports (`reportlab`), and Admin operations.
- `payments/`: Provider abstraction (`PaymentProvider`) supporting **Payzone Morocco**, **CMI (Centre Monétique Interbancaire)**, and a **cryptographically signed Sandbox Test Gateway** for local/QA verification.
- `api/`: Versioned `/api/v1/` routers (`auth`, `users`, `predictions`, `market`, `reports`, `subscriptions`, `payments`, `webhooks`, `admin`, `system`).

### 2.2 Moroccan Payment Gateway Architecture

- **Stripe** is not natively available to Moroccan-registered companies billing in MAD.
- **Payzone Morocco** and **CMI** accept Moroccan CMI cards and international Visa/Mastercard in MAD via 3D-Secure hosted checkout + server-to-server IPN/webhooks signed via HMAC-SHA256 (Payzone) or SHA-512 parameter hash (CMI).
- Because automated card-on-file recurring debits require specialized acquiring-bank tokenization clearance in Morocco, the subscription engine supports:
  1. **Verified Webhook Activation**: Paid subscriptions only activate after server-side signature verification and idempotent `payment_webhook_events` recording.
  2. **Period & Renewal Management**: Monthly billing period tracking, expiration checks, and **invoice + renewal checkout link generation** when automated card-on-file tokenization is not active.

### 2.3 Security Controls

- **Passwords**: Argon2id (`argon2-cffi` via `passlib`/direct) with automatic verification.
- **Tokens & Cookies**: Short-lived JWT access tokens + HttpOnly `SameSite=Lax` refresh cookies (and optional `Bearer` header for API clients), plus CSRF token verification on cookie-authenticated state-changing endpoints.
- **Rate Limiting**: Brute-force login/auth throttling + API rate limits.
- **Data Isolation**: Every user-scoped resource (`predictions`, `saved_properties`, `reports`, `subscriptions`, `invoices`, `payments`) enforces `user_id == current_user.id` unless `ADMIN` role.
- **Pickle Provenance**: SHA-256 verification on `ml_artifacts/immo_artifacts.pkl` prior to loading.
