from datetime import timedelta
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models import ApplicationSetting, Plan, Role

DEFAULT_ROLES = [
    ("USER", "Standard platform user"),
    ("ADMIN", "Platform administrator"),
]

DEFAULT_PLANS = [
    {
        "code": "FREE",
        "name": "Free",
        "description": "Ideal to discover AI property valuations in Morocco.",
        "price_mad_centimes": 0,
        "monthly_quota": 3,
        "sort_order": 1,
        "features_json": {
            "analytics_level": "basic",
            "history_limit": 10,
            "pdf_export": False,
            "property_comparison": False,
            "priority_support": False,
            "team_enabled": False,
        },
    },
    {
        "code": "PRO",
        "name": "Pro",
        "description": "Suggested launch plan for agents, brokers, and active investors.",
        "price_mad_centimes": 9900,  # 99 MAD/month
        "monthly_quota": 100,
        "sort_order": 2,
        "features_json": {
            "analytics_level": "advanced",
            "history_limit": None,
            "pdf_export": True,
            "property_comparison": True,
            "priority_support": False,
            "team_enabled": False,
        },
    },
    {
        "code": "BUSINESS",
        "name": "Business",
        "description": "Suggested launch plan for agencies, developers, and advisory teams.",
        "price_mad_centimes": 29900,  # 299 MAD/month
        "monthly_quota": 500,
        "sort_order": 3,
        "features_json": {
            "analytics_level": "advanced",
            "history_limit": None,
            "pdf_export": True,
            "property_comparison": True,
            "priority_support": True,
            "team_enabled": True,
        },
    },
]

DEFAULT_SETTINGS = [
    (
        "commercial_pricing_disclaimer",
        {
            "text": "Plan prices shown (99 MAD/month Pro, 299 MAD/month Business) are initial configurable commercial offers and can be updated by administrators."
        },
        "Pricing disclosure displayed on public and billing pages",
    ),
    (
        "methodology_disclaimer",
        {
            "text": "Estimates are produced by the trained CatBoost model on historical listing data (2020-2026) and do not represent notarized transaction prices or formal bank appraisals."
        },
        "Methodology disclaimer included in estimation results and PDF reports",
    ),
    (
        "maintenance_mode",
        {"enabled": False, "message": ""},
        "Global maintenance mode toggle",
    ),
]


def seed_defaults(db: Session) -> None:
    for role_name, desc in DEFAULT_ROLES:
        existing = db.scalar(select(Role).where(Role.name == role_name))
        if not existing:
            db.add(Role(name=role_name, description=desc))
    db.flush()

    for plan_data in DEFAULT_PLANS:
        existing = db.scalar(select(Plan).where(Plan.code == plan_data["code"]))
        if not existing:
            db.add(Plan(**plan_data))
    db.flush()

    for key, val, desc in DEFAULT_SETTINGS:
        existing = db.scalar(select(ApplicationSetting).where(ApplicationSetting.key == key))
        if not existing:
            db.add(ApplicationSetting(key=key, value_json=val, description=desc))
    db.commit()


def default_period_bounds():
    now = utcnow()
    return now, now + timedelta(days=30)
