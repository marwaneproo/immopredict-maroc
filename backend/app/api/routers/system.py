from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.ml.pipeline import ml_registry

router = APIRouter(tags=["System"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    settings = get_settings()
    db_ok = False
    try:
        db.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    ml_ok = ml_registry.artifacts is not None and ml_registry.dataset is not None
    return {
        "status": "ok" if (db_ok and ml_ok) else "degraded",
        "app": settings.APP_NAME,
        "environment": settings.ENVIRONMENT,
        "database": "connected" if db_ok else "error",
        "ml_model": "loaded" if ml_ok else "not_loaded",
        "dataset_rows": ml_registry.dataset_rows,
        "model_version": settings.MODEL_VERSION,
    }
