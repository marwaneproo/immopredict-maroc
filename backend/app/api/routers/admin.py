from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import require_admin
from app.core.database import get_db
from app.core.errors import AppError
from app.core.security import utcnow
from app.ml.pipeline import ml_registry
from app.models import (
    ApplicationSetting,
    AuditLog,
    Payment,
    Plan,
    Prediction,
    Subscription,
    UsageRecord,
    User,
)
from app.schemas.admin import AdminSettingUpdateRequest, AdminUserOut, AdminUserStatusRequest
from app.schemas.billing import PaymentOut, PlanOut, PlanUpdateRequest
from app.services.audit_service import log_audit
from app.services.billing_service import BillingService
from app.services.subscription_service import SubscriptionService, plan_to_out

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/overview")
def admin_overview(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    now = utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    total_users = db.scalar(select(func.count(User.id))) or 0
    total_predictions = db.scalar(select(func.count(Prediction.id))) or 0
    active_subs = db.scalar(
        select(func.count(Subscription.id)).where(Subscription.status == "active")
    ) or 0

    free_plan = db.scalar(select(Plan).where(Plan.code == "FREE"))
    free_plan_id = free_plan.id if free_plan else None
    free_users = (
        db.scalar(
            select(func.count(Subscription.id)).where(
                Subscription.status == "active",
                Subscription.plan_id == free_plan_id,
            )
        )
        or 0
        if free_plan_id
        else 0
    )
    paid_users = max(0, int(active_subs) - int(free_users))

    monthly_revenue_centimes = (
        db.scalar(
            select(func.coalesce(func.sum(Payment.amount_centimes), 0)).where(
                Payment.status == "succeeded",
                Payment.paid_at >= month_start,
            )
        )
        or 0
    )
    failed_payments = (
        db.scalar(select(func.count(Payment.id)).where(Payment.status == "failed")) or 0
    )

    recent_logs = db.scalars(
        select(AuditLog).order_by(desc(AuditLog.created_at)).limit(20)
    ).all()

    return {
        "kpis": {
            "total_users": int(total_users),
            "active_subscriptions": int(active_subs),
            "free_users": int(free_users),
            "paid_users": int(paid_users),
            "total_estimations": int(total_predictions),
            "monthly_revenue_mad": round(float(monthly_revenue_centimes) / 100.0, 2),
            "failed_payments": int(failed_payments),
        },
        "ml_health": {
            "loaded": ml_registry.artifacts is not None,
            "dataset_rows": ml_registry.dataset_rows,
            "artifact_sha256": ml_registry.artifact_sha256,
            "last_error": ml_registry.last_error,
        },
        "recent_activity": [
            {
                "id": log.id,
                "action": log.action,
                "resource_type": log.resource_type,
                "resource_id": log.resource_id,
                "actor_user_id": log.actor_user_id,
                "metadata": log.metadata_json,
                "created_at": log.created_at.isoformat(),
            }
            for log in recent_logs
        ],
    }


@router.get("/users", response_model=List[AdminUserOut])
def admin_list_users(
    search: Optional[str] = Query(default=None, max_length=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    stmt = select(User).options(joinedload(User.role)).order_by(desc(User.created_at))
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where((User.email.ilike(like)) | (User.full_name.ilike(like)))
    users = db.scalars(stmt.limit(100)).all()
    ym = utcnow().strftime("%Y-%m")

    out: List[AdminUserOut] = []
    for u in users:
        sub, effective_plan, usage = SubscriptionService.get_effective_subscription(db, u.id)
        pred_count = db.scalar(select(func.count(Prediction.id)).where(Prediction.user_id == u.id)) or 0
        out.append(
            AdminUserOut(
                id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=u.role.name if u.role else "USER",
                is_active=u.is_active,
                is_verified=u.is_verified,
                plan_code=effective_plan.code,
                subscription_status=sub.status,
                estimates_used_this_month=usage.estimates_used if usage.period_year_month == ym else 0,
                total_predictions=int(pred_count),
                created_at=u.created_at,
                last_login_at=u.last_login_at,
            )
        )
    db.commit()
    return out


@router.patch("/users/{user_id}/status")
def admin_toggle_user_status(
    user_id: str,
    payload: AdminUserStatusRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    target = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user_id))
    if not target:
        raise AppError("User not found.", status_code=404, code="user_not_found")
    if target.id == admin_user.id and not payload.is_active:
        raise AppError("Administrators cannot suspend their own account.", status_code=400, code="self_suspend_forbidden")
    target.is_active = payload.is_active
    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="admin.user_status_changed",
        resource_type="user",
        resource_id=target.id,
        metadata={"is_active": payload.is_active},
    )
    db.commit()
    return {"id": target.id, "is_active": target.is_active}


@router.get("/plans", response_model=List[PlanOut])
def admin_list_plans(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    return [plan_to_out(p) for p in SubscriptionService.list_plans(db, include_inactive=True)]


@router.patch("/plans/{plan_id}", response_model=PlanOut)
def admin_update_plan(
    plan_id: str,
    payload: PlanUpdateRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    return SubscriptionService.admin_update_plan(db, admin_user, plan_id, payload)


@router.get("/payments", response_model=List[PaymentOut])
def admin_list_payments(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.scalars(select(Payment).order_by(desc(Payment.created_at)).limit(100)).all()
    plans_by_id = {p.id: p for p in db.scalars(select(Plan)).all()}
    return [
        PaymentOut(
            id=p.id,
            merchant_reference=p.merchant_reference,
            provider=p.provider,
            provider_payment_id=p.provider_payment_id,
            plan_code=plans_by_id[p.plan_id].code if p.plan_id in plans_by_id else "",
            plan_name=plans_by_id[p.plan_id].name if p.plan_id in plans_by_id else "",
            amount_centimes=p.amount_centimes,
            amount_mad=round(p.amount_centimes / 100.0, 2),
            currency=p.currency,
            status=p.status,
            failure_reason=p.failure_reason,
            refunded_amount_centimes=p.refunded_amount_centimes,
            paid_at=p.paid_at,
            created_at=p.created_at,
        )
        for p in rows
    ]


@router.post("/payments/{payment_id}/refund", response_model=PaymentOut)
def admin_refund_payment(
    payment_id: str,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    return BillingService.admin_record_refund(db, admin_user, payment_id)


@router.get("/settings")
def admin_get_settings(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.scalars(select(ApplicationSetting).order_by(ApplicationSetting.key)).all()
    return [
        {
            "key": r.key,
            "value": r.value_json,
            "description": r.description,
            "updated_at": r.updated_at.isoformat(),
        }
        for r in rows
    ]


@router.put("/settings/{key}")
def admin_update_setting(
    key: str,
    payload: AdminSettingUpdateRequest,
    db: Session = Depends(get_db),
    admin_user: User = Depends(require_admin),
):
    setting = db.scalar(select(ApplicationSetting).where(ApplicationSetting.key == key))
    if not setting:
        setting = ApplicationSetting(
            key=key,
            value_json=payload.value,
            description=payload.description or "",
            updated_by_user_id=admin_user.id,
        )
        db.add(setting)
    else:
        setting.value_json = payload.value
        if payload.description is not None:
            setting.description = payload.description
        setting.updated_by_user_id = admin_user.id

    log_audit(
        db,
        actor_user_id=admin_user.id,
        action="admin.setting_updated",
        resource_type="application_setting",
        resource_id=key,
    )
    db.commit()
    return {"key": setting.key, "value": setting.value_json, "description": setting.description}


@router.get("/audit-logs")
def admin_audit_logs(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin),
):
    rows = db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(limit)).all()
    return [
        {
            "id": r.id,
            "actor_user_id": r.actor_user_id,
            "action": r.action,
            "resource_type": r.resource_type,
            "resource_id": r.resource_id,
            "ip_address": r.ip_address,
            "metadata": r.metadata_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.get("/ml-health")
def admin_ml_health(_admin: User = Depends(require_admin)):
    return ml_registry.get_metadata()
