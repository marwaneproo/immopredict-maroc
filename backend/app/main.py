from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.deps import enforce_api_rate_limit
from app.api.routers import admin, auth, billing, market, predictions, reports, system, webhooks
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.core.errors import register_exception_handlers
from app.core.seed import seed_defaults
from app.ml.pipeline import ml_registry


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists in dev/test and seed roles/plans/settings
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_defaults(db)
    finally:
        db.close()

    # Load and SHA-256 verify CatBoost artifacts + dataset
    ml_registry.load()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="ImmoPredict Maroc API",
        description="AI-Powered Moroccan Real Estate Intelligence & Valuation SaaS API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
    )

    register_exception_handlers(app)

    prefix = settings.API_V1_PREFIX
    rate_dep = [Depends(enforce_api_rate_limit)]

    app.include_router(system.router, prefix=prefix)
    app.include_router(auth.router, prefix=prefix, dependencies=rate_dep)
    app.include_router(market.router, prefix=prefix, dependencies=rate_dep)
    app.include_router(predictions.router, prefix=prefix, dependencies=rate_dep)
    app.include_router(reports.router, prefix=prefix, dependencies=rate_dep)
    app.include_router(billing.router, prefix=prefix, dependencies=rate_dep)
    app.include_router(webhooks.router, prefix=prefix)
    app.include_router(admin.router, prefix=prefix, dependencies=rate_dep)

    return app


app = create_app()
