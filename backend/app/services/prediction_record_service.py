import secrets
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.security import utcnow
from app.ml.pipeline import PredictionService
from app.models import Prediction, SavedProperty, User
from app.schemas.prediction import PredictionInput, PredictionOut, SavePropertyRequest, SavedPropertyOut
from app.services.audit_service import log_audit
from app.services.subscription_service import SubscriptionService


def _generate_ref() -> str:
    return f"EST-{utcnow().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"


def prediction_to_out(pred: Prediction) -> PredictionOut:
    return PredictionOut(
        id=pred.id,
        reference_code=pred.reference_code,
        ville=pred.ville,
        quartier=pred.quartier,
        type_bien=pred.type_bien,
        standing=pred.standing,
        superficie=pred.superficie,
        nb_chambres=pred.nb_chambres,
        nb_salles_bain=pred.nb_salles_bain,
        etage=pred.etage,
        parking=pred.parking,
        ascenseur=pred.ascenseur,
        terrasse=pred.terrasse,
        annee=pred.annee,
        mois=pred.mois,
        estimated_price_mad=float(pred.estimated_price_mad),
        price_per_m2_mad=float(pred.price_per_m2_mad),
        indicative_range_low_mad=float(pred.indicative_range_low_mad),
        indicative_range_high_mad=float(pred.indicative_range_high_mad),
        indicative_score=pred.indicative_score,
        model_version=pred.model_version,
        comparables=dict(pred.comparable_stats_json or {}),
        notes=pred.notes,
        is_saved=pred.saved_entry is not None,
        created_at=pred.created_at,
    )


class PredictionRecordService:
    @staticmethod
    def create_prediction(db: Session, user: User, payload: PredictionInput) -> PredictionOut:
        now = utcnow()
        infos = payload.model_dump()
        infos["annee"] = infos.get("annee") or now.year
        infos["mois"] = infos.get("mois") or now.month

        # Validate ML inputs BEFORE consuming quota so invalid requests never burn quota
        PredictionService.validate_inputs(infos)

        # Consume quota inside transaction, then run CatBoost inference & persist
        SubscriptionService.consume_estimate_quota(db, user)
        result = PredictionService.predict(infos)

        pred = Prediction(
            user_id=user.id,
            reference_code=_generate_ref(),
            ville=infos["ville"],
            quartier=infos["quartier"],
            type_bien=infos["type_bien"],
            standing=infos["standing"],
            superficie=infos["superficie"],
            nb_chambres=infos["nb_chambres"],
            nb_salles_bain=infos["nb_salles_bain"],
            etage=infos["etage"],
            parking=infos["parking"],
            ascenseur=infos["ascenseur"],
            terrasse=infos["terrasse"],
            annee=infos["annee"],
            mois=infos["mois"],
            estimated_price_mad=result["estimated_price_mad"],
            price_per_m2_mad=result["price_per_m2_mad"],
            indicative_range_low_mad=result["indicative_range_low_mad"],
            indicative_range_high_mad=result["indicative_range_high_mad"],
            indicative_score=result["indicative_score"],
            model_version=result["model_version"],
            comparable_stats_json=result["comparables"],
            notes=payload.notes,
        )
        db.add(pred)
        db.flush()

        log_audit(
            db,
            actor_user_id=user.id,
            action="prediction.created",
            resource_type="prediction",
            resource_id=pred.id,
            metadata={"reference_code": pred.reference_code, "ville": pred.ville, "quartier": pred.quartier},
        )
        db.commit()
        pred = db.scalar(
            select(Prediction).options(joinedload(Prediction.saved_entry)).where(Prediction.id == pred.id)
        )
        assert pred is not None
        return prediction_to_out(pred)

    @staticmethod
    def list_user_predictions(
        db: Session,
        user: User,
        *,
        search: Optional[str] = None,
        ville: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        sub, effective_plan, _ = SubscriptionService.get_effective_subscription(db, user.id)
        history_limit = (effective_plan.features_json or {}).get("history_limit")
        is_admin = user.role and user.role.name == "ADMIN"

        stmt = (
            select(Prediction)
            .options(joinedload(Prediction.saved_entry))
            .where(Prediction.user_id == user.id)
        )
        if ville:
            stmt = stmt.where(Prediction.ville == ville)
        if date_from:
            stmt = stmt.where(Prediction.created_at >= date_from)
        if date_to:
            stmt = stmt.where(Prediction.created_at <= date_to)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                (Prediction.reference_code.ilike(like))
                | (Prediction.ville.ilike(like))
                | (Prediction.quartier.ilike(like))
                | (Prediction.type_bien.ilike(like))
            )

        total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        eff_limit = min(limit, history_limit) if (not is_admin and history_limit) else limit
        rows = db.scalars(stmt.order_by(desc(Prediction.created_at)).offset(offset).limit(eff_limit)).all()
        return {
            "total": int(total),
            "history_limited_to": None if is_admin else history_limit,
            "items": [prediction_to_out(r) for r in rows],
        }

    @staticmethod
    def get_user_prediction(db: Session, user: User, prediction_id: str) -> Prediction:
        pred = db.scalar(
            select(Prediction)
            .options(joinedload(Prediction.saved_entry))
            .where(Prediction.id == prediction_id, Prediction.user_id == user.id)
        )
        if not pred:
            raise AppError("Estimation not found.", status_code=404, code="prediction_not_found")
        return pred

    @staticmethod
    def delete_user_prediction(db: Session, user: User, prediction_id: str) -> None:
        pred = PredictionRecordService.get_user_prediction(db, user, prediction_id)
        log_audit(
            db,
            actor_user_id=user.id,
            action="prediction.deleted",
            resource_type="prediction",
            resource_id=pred.id,
        )
        db.delete(pred)
        db.commit()

    @staticmethod
    def save_property(db: Session, user: User, payload: SavePropertyRequest) -> SavedPropertyOut:
        pred = PredictionRecordService.get_user_prediction(db, user, payload.prediction_id)
        existing = db.scalar(
            select(SavedProperty).where(
                SavedProperty.user_id == user.id,
                SavedProperty.prediction_id == pred.id,
            )
        )
        if existing:
            existing.label = payload.label.strip()
            existing.notes = payload.notes
            saved = existing
        else:
            saved = SavedProperty(
                user_id=user.id,
                prediction_id=pred.id,
                label=payload.label.strip(),
                notes=payload.notes,
            )
            db.add(saved)
        db.commit()
        db.refresh(saved)
        db.refresh(pred)
        return SavedPropertyOut(
            id=saved.id,
            prediction_id=saved.prediction_id,
            label=saved.label,
            notes=saved.notes,
            created_at=saved.created_at,
            prediction=prediction_to_out(pred),
        )

    @staticmethod
    def list_saved_properties(db: Session, user: User) -> List[SavedPropertyOut]:
        rows = db.scalars(
            select(SavedProperty)
            .options(joinedload(SavedProperty.prediction).joinedload(Prediction.saved_entry))
            .where(SavedProperty.user_id == user.id)
            .order_by(desc(SavedProperty.created_at))
        ).all()
        return [
            SavedPropertyOut(
                id=r.id,
                prediction_id=r.prediction_id,
                label=r.label,
                notes=r.notes,
                created_at=r.created_at,
                prediction=prediction_to_out(r.prediction),
            )
            for r in rows
        ]

    @staticmethod
    def remove_saved_property(db: Session, user: User, saved_id: str) -> None:
        saved = db.scalar(
            select(SavedProperty).where(SavedProperty.id == saved_id, SavedProperty.user_id == user.id)
        )
        if not saved:
            raise AppError("Saved property not found.", status_code=404, code="saved_not_found")
        db.delete(saved)
        db.commit()

    @staticmethod
    def get_user_dashboard(db: Session, user: User) -> Dict[str, Any]:
        sub, effective_plan, usage = SubscriptionService.get_effective_subscription(db, user.id)
        sub_out = SubscriptionService.to_out(sub, effective_plan, usage)

        total_estimates = db.scalar(
            select(func.count(Prediction.id)).where(Prediction.user_id == user.id)
        ) or 0
        avg_price = db.scalar(
            select(func.avg(Prediction.estimated_price_mad)).where(Prediction.user_id == user.id)
        )
        saved_count = db.scalar(
            select(func.count(SavedProperty.id)).where(SavedProperty.user_id == user.id)
        ) or 0

        recent = db.scalars(
            select(Prediction)
            .options(joinedload(Prediction.saved_entry))
            .where(Prediction.user_id == user.id)
            .order_by(desc(Prediction.created_at))
            .limit(8)
        ).all()

        # Activity by month (last 6 months of user predictions)
        all_user_preds = db.scalars(
            select(Prediction)
            .where(Prediction.user_id == user.id)
            .order_by(Prediction.created_at.asc())
        ).all()
        monthly_counts: Dict[str, int] = {}
        for p in all_user_preds:
            ym = p.created_at.strftime("%Y-%m")
            monthly_counts[ym] = monthly_counts.get(ym, 0) + 1
        estimation_activity = [{"month": k, "count": v} for k, v in sorted(monthly_counts.items())[-6:]]

        db.commit()
        return {
            "kpis": {
                "total_estimates": int(total_estimates),
                "remaining_monthly_estimates": sub_out.remaining_quota,
                "estimates_used_this_month": sub_out.estimates_used,
                "monthly_quota": sub_out.monthly_quota,
                "avg_estimated_price_mad": round(float(avg_price), 2) if avg_price else 0.0,
                "saved_properties_count": int(saved_count),
            },
            "subscription": sub_out.model_dump(),
            "recent_estimates": [prediction_to_out(r).model_dump() for r in recent],
            "estimation_activity": estimation_activity,
        }
