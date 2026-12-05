# ImmoPredict Maroc

### AI-Powered Real Estate Intelligence Platform

\<p align="center">   \<strong>Intelligent Property Valuation. Data-Driven Market Insights. Smarter Real Estate Decisions.\</strong> \</p>

\<p align="center">   \<img src="[https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white](https://img.shields.io/badge/Python-3.12-3776AB?logo=python\&logoColor=white)" alt="Python"/>   \<img src="[https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi&logoColor=white](https://img.shields.io/badge/FastAPI-Backend-009688?logo=fastapi\&logoColor=white)" alt="FastAPI"/>   \<img src="[https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black](https://img.shields.io/badge/React-18-61DAFB?logo=react\&logoColor=black)" alt="React"/>   \<img src="[https://img.shields.io/badge/TypeScript-Frontend-3178C6?logo=typescript&logoColor=white](https://img.shields.io/badge/TypeScript-Frontend-3178C6?logo=typescript\&logoColor=white)" alt="TypeScript"/>   \<img src="[https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql&logoColor=white](https://img.shields.io/badge/PostgreSQL-Database-4169E1?logo=postgresql\&logoColor=white)" alt="PostgreSQL"/>   \<img src="[https://img.shields.io/badge/CatBoost-Machine%20Learning-FFCC00](https://img.shields.io/badge/CatBoost-Machine%20Learning-FFCC00)" alt="CatBoost"/>   \<img src="[https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker&logoColor=white](https://img.shields.io/badge/Docker-Containerized-2496ED?logo=docker\&logoColor=white)" alt="Docker"/> \</p>

---

## Overview

**ImmoPredict Maroc** is an AI-powered real estate intelligence platform designed to modernize property valuation and market analysis in Morocco.

The platform combines machine learning, historical real estate data, interactive analytics, and a subscription-based SaaS architecture to help users understand property values and make more informed real estate decisions.

Built around a preserved CatBoost valuation pipeline and a dataset of 36,973 historical property listings covering 2020–2026, ImmoPredict Maroc transforms real estate data into actionable insights through an integrated digital experience.

Beyond property price estimation, the platform provides market intelligence, personalized dashboards, historical estimation tracking, PDF reports, subscription management, and administrative tools.

**The objective is to build a complete real estate technology product, not just a machine learning prediction application.**

---

## Key Features

### 1. AI-Powered Property Valuation

An intelligent property estimation engine powered by the existing CatBoost model.

- Property price prediction in MAD.
- Dynamic city and neighborhood selection.
- Property characteristics validation.
- Price-per-square-meter calculation.
- Indicative price range.
- Indicative quality score.
- Comparable property statistics.
- Estimation history.
- Property comparison.
- Professional PDF report generation.

The original preprocessing and prediction pipeline is preserved, including its feature engineering, TargetEncoder, OrdinalEncoder, and inverse logarithmic transformation.

### 2. Real Estate Market Intelligence

Interactive market analytics built on historical Moroccan property listing data.

- Analysis across 6 Moroccan cities.
- Coverage of 60 neighborhoods.
- Average and median property prices.
- Price-per-square-meter analysis.
- Property type distribution.
- Historical market trends.
- City and neighborhood comparisons.
- Interactive filters.
- Data-driven market exploration.

The platform distinguishes historical listing prices from verified transaction prices.

### 3. Premium SaaS Experience

A modern web application designed for a professional user experience.

- Commercial landing page.
- Responsive user interface.
- Personalized dashboard.
- User authentication.
- Protected application routes.
- Estimation management.
- Saved properties.
- Subscription management.
- Billing history.
- Account settings.

### 4. Subscription & Payment Management

A configurable monetization system designed for a commercial SaaS environment.

Subscription plans:

| Plan     | Monthly Price | Monthly Estimates |
| -------- | ------------: | ----------------: |
| FREE     |         0 MAD |                 3 |
| PRO      |        99 MAD |               100 |
| BUSINESS |       299 MAD |               500 |

Features:

- Configurable subscription plans.
- Server-side usage enforcement.
- Monthly quota management.
- Payment provider abstraction.
- Payzone integration architecture.
- CMI integration architecture.
- Signed sandbox payment provider.
- Cryptographic webhook verification.
- Idempotent payment processing.
- Subscription activation and expiration.
- Payment monitoring.
- MAD-denominated invoices.

Production payment processing requires valid merchant credentials, provider approval, and production configuration.

### 5. Administration Panel

A dedicated administration environment with role-based access control.

- User management.
- Subscription monitoring.
- Plan pricing and quota configuration.
- Payment monitoring.
- Refund management.
- Machine learning service health.
- Audit logs.
- Platform activity monitoring.

### 6. Security & Reliability

- JWT-based authentication.
- Secure password hashing.
- Role-based access control.
- Input validation.
- Server-side authorization.
- Payment webhook verification.
- Database transactions.
- Atomic monthly quota enforcement.
- SHA-256 model artifact integrity verification.
- Centralized error handling.

---

## System Architecture

ImmoPredict Maroc follows a modular architecture separating the frontend, backend, database, and machine learning components.

```text
                 IMMOPREDICT MAROC
                          |
             +------------+------------+
             |                         |
       PUBLIC WEBSITE             SAAS DASHBOARD
             |                         |
             +------------+------------+
                          |
                 REACT + TYPESCRIPT
                          |
                    REST API
                          |
                    FASTAPI
                          |
          +---------------+----------------+
          |               |                |
     AUTHENTICATION    BUSINESS LOGIC    ADMINISTRATION
          |               |                |
          +---------------+----------------+
                          |
                 SERVICE LAYER
                          |
       +------------------+------------------+
       |                  |                  |
  ML PREDICTION      SUBSCRIPTIONS       REPORTS
       |                  |                  |
   CATBOOST           PAYMENTS           PDF ENGINE
       |                  |                  |
       +------------------+------------------+
                          |
                     POSTGRESQL
                          |
             USERS / PLANS / PAYMENTS
             PREDICTIONS / USAGE / LOGS
```

### Architecture Principles

- Separation of concerns.
- Modular backend services.
- Reusable frontend components.
- Database-driven business logic.
- Secure API communication.
- Reusable machine learning inference.
- Scalable service organization.
- Containerized deployment.

---

## Technology Stack

| Layer            | Technologies                  |
| ---------------- | ----------------------------- |
| Frontend         | React 18, TypeScript, Vite    |
| UI & Styling     | Tailwind CSS, shadcn/ui       |
| Data Fetching    | TanStack Query                |
| Charts           | Recharts                      |
| Backend          | Python 3.12, FastAPI          |
| Validation       | Pydantic                      |
| ORM              | SQLAlchemy 2.0                |
| Database         | PostgreSQL                    |
| Migrations       | Alembic                       |
| Machine Learning | CatBoost                      |
| Data Processing  | Pandas, NumPy                 |
| Encoding         | TargetEncoder, OrdinalEncoder |
| PDF Reports      | ReportLab                     |
| Payments         | Payzone, CMI, Signed Sandbox  |
| Infrastructure   | Docker, Docker Compose        |
| Backend Testing  | Pytest                        |
| Frontend Testing | Vitest                        |

---

## Machine Learning Pipeline

The core valuation engine uses the existing trained CatBoost model.

### Dataset

| Property              | Description                  |
| --------------------- | ---------------------------- |
| Dataset               | data_national_immobilier.csv |
| Records               | 36,973 listings              |
| Period                | 2020–2026                    |
| Columns               | 24                           |
| Geographic coverage   | 6 Moroccan cities            |
| Neighborhood coverage | 60 neighborhoods             |

### Prediction Workflow

```text
Property Input
      |
      v
Input Validation
      |
      v
Feature Engineering
      |
      v
TargetEncoder
      |
      v
OrdinalEncoder
      |
      v
CatBoost Inference
      |
      v
Inverse Log Transformation
      |
      v
Estimated Property Price
      |
      v
Price Range & Market Comparisons
      |
      v
User Dashboard / PDF Report
```

### Model Preservation

The original model artifact is maintained at:

`ml_artifacts/immo_artifacts.pkl`

The prediction pipeline preserves:

- Exact 14-feature engineering.
- Original preprocessing logic.
- TargetEncoder.
- OrdinalEncoder.
- CatBoost inference.
- `expm1` inverse logarithmic transformation.
- SHA-256 artifact integrity verification.

Documented model metrics:

| Metric |  Value |
| ------ | -----: |
| R²     | 0.9794 |
| MAPE   |  8.85% |

These are project-reported metrics and should be interpreted according to the original evaluation methodology.

**Important:** Historical listing prices are not necessarily completed transaction prices. Model estimates and indicative price ranges are informational and do not constitute certified property valuations.

---

## Project Structure

```text
immopredict-maroc/
│
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── core/
│   │   ├── models/
│   │   ├── schemas/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── ml/
│   │   ├── payments/
│   │   └── main.py
│   │
│   ├── tests/
│   ├── alembic/
│   └── requirements.txt
│
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── layouts/
│   │   ├── pages/
│   │   ├── features/
│   │   ├── hooks/
│   │   ├── services/
│   │   ├── contexts/
│   │   └── lib/
│   │
│   └── package.json
│
├── ml_artifacts/
│   └── immo_artifacts.pkl
│
├── data/
│   └── data_national_immobilier.csv
│
├── legacy/
│   └── Original Streamlit Application
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── IMPLEMENTATION_PLAN.md
│   ├── API_DOCUMENTATION.md
│   ├── PAYMENT_SETUP.md
│   └── DEPLOYMENT.md
│
├── docker-compose.yml
├── .env.example
├── .gitignore
├── start_project.bat
└── README.md
```

---

## Getting Started

### Prerequisites

Make sure you have installed:

- Git
- Docker Desktop
- Docker Compose
- Node.js
- Python 3.12 (for local development)

### 1. Clone the Repository

```bash
git clone https://github.com/marwaneproo/immopredict-maroc.git

cd immopredict-maroc
```

### 2. Configure Environment Variables

Create your local environment file:

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Configure the required database, authentication, application, and payment environment variables.

Never commit production credentials or secrets.

### 3. Launch with Docker

Recommended method:

```bash
docker compose up -d --build
```

On Windows, you can also use:

```bat
start_project.bat
```

### 4. Access the Application

| Service           | URL                                                      |
| ----------------- | -------------------------------------------------------- |
| Frontend          | [http://localhost:3000](http://localhost:3000)           |
| Backend API       | [http://localhost:8000](http://localhost:8000)           |
| API Documentation | [http://localhost:8000/docs](http://localhost:8000/docs) |

---

## Local Development

### Backend Setup

```bash
cd backend

python -m venv .venv
```

Activate the environment.

Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Apply database migrations:

```bash
alembic upgrade head
```

Start the API:

```bash
uvicorn app.main:app --reload
```

### Frontend Setup

Open another terminal:

```bash
cd frontend

npm install

npm run dev
```

The development frontend will be available at:

[http://localhost:5173](http://localhost:5173)

---

## Testing

### Backend

```bash
cd backend

pytest -v
```

### Frontend

```bash
cd frontend

npm run test
```

Run the integration and payment sandbox tests according to the project documentation.

---

## Payment Configuration

ImmoPredict Maroc uses a payment provider abstraction to separate payment business logic from individual gateway implementations.

Supported provider architectures:

- Payzone.
- CMI.
- Signed Sandbox.

Before enabling real payments:

1. Obtain an eligible merchant account.
2. Configure provider credentials.
3. Configure webhook endpoints.
4. Verify signatures and callback handling.
5. Test successful and failed transactions.
6. Validate subscription activation and renewal workflows.
7. Switch to production mode only after provider approval.

See `docs/PAYMENT_SETUP.md` for configuration details.

---

## Documentation

Additional technical documentation is available in the `docs/` directory:

| Document               | Description                                 |
| ---------------------- | ------------------------------------------- |
| ARCHITECTURE.md        | System architecture and technical decisions |
| IMPLEMENTATION_PLAN.md | Development phases and implementation scope |
| API_DOCUMENTATION.md   | Backend endpoints and API usage             |
| PAYMENT_SETUP.md       | Payment provider configuration              |
| DEPLOYMENT.md          | Deployment and production setup             |

---

## Roadmap

- [x] Preserve the original CatBoost valuation pipeline.
- [x] Integrate the historical real estate dataset.
- [x] Establish FastAPI and React architecture.
- [x] Implement market intelligence capabilities.
- [x] Establish subscription and payment architecture.
- [x] Implement administrative capabilities.
- [x] Establish automated testing structure.
- [ ] Complete production merchant onboarding.
- [ ] Configure production payment credentials.
- [ ] Deploy the platform to a production environment.
- [ ] Monitor real-world usage and prediction performance.
- [ ] Expand market coverage and analytical capabilities.

---

## Business Vision

ImmoPredict Maroc aims to make real estate intelligence more accessible through artificial intelligence and data engineering.

The platform brings together three essential capabilities:

**Property Intelligence** — Estimate property values using machine learning.

**Market Intelligence** — Understand historical listing patterns, compare geographic markets, and explore real estate data.

**Digital Intelligence** — Deliver these capabilities through a secure, scalable, subscription-based SaaS experience.

The long-term vision is to establish a modern real estate intelligence platform adapted to the Moroccan market.

---

## Disclaimer

ImmoPredict Maroc provides AI-generated property estimates and historical market analytics for informational purposes.

Estimates are not certified appraisals, legal valuations, or guarantees of actual transaction prices. Historical listing data may differ from completed property transactions.

Subscription availability, payment processing, and commercial services depend on the deployment environment and valid provider configuration.

---

## Author

**Marwane El Abbadi**

Data & AI Engineering Student | AI & Data Engineering Enthusiast

GitHub: [@marwaneproo](https://github.com/marwaneproo)

---

\<p align="center">
&#x20; \<strong>ImmoPredict Maroc\</strong>\<br/>
&#x20; Turning Real Estate Data into Intelligent Decisions.
\</p>

