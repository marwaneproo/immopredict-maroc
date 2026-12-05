from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.ml.pipeline import ml_registry
from app.models import User
from app.schemas.market import MarketOverviewOut, MarketSummaryRequest
from app.services.market_service import MarketService
from app.services.subscription_service import SubscriptionService

router = APIRouter(prefix="/market", tags=["Market Intelligence"])


@router.get("/public-coverage")
def get_public_coverage():
    return MarketService.get_public_coverage()


@router.get("/metadata")
def get_ml_metadata():
    return ml_registry.get_metadata()


@router.get("/analytics", response_model=MarketOverviewOut)
def get_market_analytics(
    ville: Optional[str] = Query(default=None),
    quartier: Optional[str] = Query(default=None),
    type_bien: Optional[str] = Query(default=None),
    standing: Optional[str] = Query(default=None),
    annee: Optional[int] = Query(default=None, ge=2020, le=2026),
    min_price: Optional[float] = Query(default=None, ge=0),
    max_price: Optional[float] = Query(default=None, ge=0),
    min_surface: Optional[float] = Query(default=None, ge=0),
    max_surface: Optional[float] = Query(default=None, ge=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _, effective_plan, _ = SubscriptionService.get_effective_subscription(db, current_user.id)
    is_admin = current_user.role and current_user.role.name == "ADMIN"
    advanced = is_admin or (effective_plan.features_json or {}).get("analytics_level") == "advanced"

    filters = MarketSummaryRequest(
        ville=ville or None,
        quartier=quartier or None,
        type_bien=type_bien or None,
        standing=standing or None,
        annee=annee,
        min_price=min_price,
        max_price=max_price,
        min_surface=min_surface,
        max_surface=max_surface,
    )
    return MarketService.analyze(filters, advanced_access=advanced)
