from datetime import timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.errors import AppError
from app.core.security import utcnow
from app.models import Plan, Subscription, UsageRecord, User
from app.schemas.billing import PlanOut, PlanUpdateRequest, SubscriptionOut
from app.services.audit_service import log_audit


def _as_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def plan_to_out(plan: Plan) -> PlanOut:
    return PlanOut(
        id=plan.id,
        code=plan.code,
        name=plan.name,
        description=plan.description,
        price_mad_centimes=plan.price_mad_centimes,
        price_mad=round(plan.price_mad_centimes / 100.0, 2),
        monthly_quota=plan.monthly_quota,
        features=dict(plan.features_json or {}),
        is_active=plan.is_active,
        sort_order=plan.sort_order,
    )


class SubscriptionService:
    @staticmethod
    def list_plans(db: Session, include_inactive: bool = False) -> List[Plan]:
        stmt = select(Plan).order_by(Plan.sort_order.asc())
        if not include_inactive:
            stmt = stmt.where(Plan.is_active.is_(True))
        return list(db.scalars(stmt).all())

    @staticmethod
    def get_effective_subscription(db: Session, user_id: str) -> Tuple[Subscription, Plan, UsageRecord]:
        now = utcnow()
        period_ym = now.strftime("%Y-%m")

        sub = db.scalar(
            select(Subscription)
            .options(joinedload(Subscription.plan))
            .where(Subscription.user_id == user_id)
            .order_by(Subscription.created_at.desc())
        )

        free_plan = db.scalar(select(Plan).where(Plan.code == "FREE"))
        if not free_plan:
            raise AppError("System FREE plan missing.", status_code=500, code="system_not_seeded")

        if not sub:
            sub = Subscription(
                user_id=user_id,
                plan_id=free_plan.id,
                status="active",
                current_period_start=now,
                current_period_end=now + timedelta(days=30),
                renewal_mode="manual_invoice",
            )
            db.add(sub)
            db.flush()
            sub.plan = free_plan

        # Check expiration on non-FREE or cancelling subscriptions
        period_end = _as_utc(sub.current_period_end)
        if period_end and period_end <= now and sub.status == "active":
            if sub.plan.code == "FREE":
                # Free tier automatically rolls over monthly period
                sub.current_period_start = now
                sub.current_period_end = now + timedelta(days=30)
            elif sub.cancel_at_period_end:
                sub.status = "cancelled"
            else:
                sub.status = "expired"
            db.flush()

        # Effective plan: if paid subscription is expired or cancelled, fall back to FREE entitlements
        effective_plan = sub.plan if sub.status == "active" else free_plan

        usage = db.scalar(
            select(UsageRecord).where(
                UsageRecord.user_id == user_id,
                UsageRecord.period_year_month == period_ym,
            )
        )
        if not usage:
            usage = UsageRecord(
                user_id=user_id,
                period_year_month=period_ym,
                estimates_used=0,
                quota_limit_snapshot=effective_plan.monthly_quota,
            )
            db.add(usage)
            db.flush()
        elif usage.quota_limit_snapshot != effective_plan.monthly_quota:
            usage.quota_limit_snapshot = effective_plan.monthly_quota
            db.flush()

        return sub, effective_plan, usage

    @staticmethod
    def to_out(sub: Subscription, effective_plan: Plan, usage: UsageRecord) -> SubscriptionOut:
        remaining = max(0, effective_plan.monthly_quota - usage.estimates_used)
        return SubscriptionOut(
            id=sub.id,
            plan=plan_to_out(effective_plan),
            status=sub.status,
            current_period_start=sub.current_period_start,
            current_period_end=sub.current_period_end,
            cancel_at_period_end=sub.cancel_at_period_end,
            cancelled_at=sub.cancelled_at,
            renewal_mode=sub.renewal_mode,
            estimates_used=usage.estimates_used,
            monthly_quota=effective_plan.monthly_quota,
            remaining_quota=remaining,
            period_year_month=usage.period_year_month,
        )

    @staticmethod
    def consume_estimate_quota(db: Session, user: User) -> Tuple[Subscription, Plan, UsageRecord]:
        """Atomically validates and increments monthly estimation quota inside a DB transaction."""
        now = utcnow()
        period_ym = now.strftime("%Y-%m")
        sub, effective_plan, usage = SubscriptionService.get_effective_subscription(db, user.id)

        # Lock usage row on PostgreSQL / RDBMS supporting FOR UPDATE
        bind = db.get_bind()
        if bind and bind.dialect.name != "sqlite":
            usage = db.scalar(
                select(UsageRecord)
                .where(UsageRecord.id == usage.id)
                .with_for_update()
            )
            assert usage is not None

        is_admin = user.role and user.role.name == "ADMIN"
        if not is_admin and usage.estimates_used >= effective_plan.monthly_quota:
            raise AppError(
                f"Monthly estimate quota reached ({usage.estimates_used}/{effective_plan.monthly_quota}) on {effective_plan.name} plan. Upgrade your plan to continue.",
                status_code=403,
                code="quota_exceeded",
                details={
                    "current_plan": effective_plan.code,
                    "estimates_used": usage.estimates_used,
                    "monthly_quota": effective_plan.monthly_quota,
                    "period": period_ym,
                },
            )

        usage.estimates_used += 1
        db.flush()
        return sub, effective_plan, usage

    @staticmethod
    def activate_paid_plan(
        db: Session,
        *,
        user_id: str,
        plan: Plan,
        renewal_mode: str = "manual_invoice",
    ) -> Subscription:
        now = utcnow()
        period_ym = now.strftime("%Y-%m")
        sub = db.scalar(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .order_by(Subscription.created_at.desc())
        )
        if not sub:
            sub = Subscription(
                user_id=user_id,
                plan_id=plan.id,
                status="active",
                current_period_start=now,
                current_period_end=now + timedelta(days=30),
                cancel_at_period_end=False,
                renewal_mode=renewal_mode,
            )
            db.add(sub)
        else:
            sub.plan_id = plan.id
            sub.status = "active"
            sub.current_period_start = now
            sub.current_period_end = now + timedelta(days=30)
            sub.cancel_at_period_end = False
            sub.cancelled_at = None
            sub.renewal_mode = renewal_mode

        usage = db.scalar(
            select(UsageRecord).where(
                UsageRecord.user_id == user_id,
                UsageRecord.period_year_month == period_ym,
            )
        )
        if usage:
            usage.quota_limit_snapshot = plan.monthly_quota
        else:
            db.add(
                UsageRecord(
                    user_id=user_id,
                    period_year_month=period_ym,
                    estimates_used=0,
                    quota_limit_snapshot=plan.monthly_quota,
                )
            )
        db.flush()
        return sub

    @staticmethod
    def cancel_subscription(db: Session, user: User) -> SubscriptionOut:
        sub, effective_plan, usage = SubscriptionService.get_effective_subscription(db, user.id)
        if effective_plan.code == "FREE":
            raise AppError("The Free plan cannot be cancelled.", status_code=400, code="cannot_cancel_free")
        sub.cancel_at_period_end = True
        sub.cancelled_at = utcnow()
        log_audit(
            db,
            actor_user_id=user.id,
            action="subscription.cancel_scheduled",
            resource_type="subscription",
            resource_id=sub.id,
            metadata={"plan_code": effective_plan.code},
        )
        db.commit()
        db.refresh(sub)
        return SubscriptionService.to_out(sub, effective_plan, usage)

    @staticmethod
    def admin_update_plan(db: Session, admin_user: User, plan_id: str, payload: PlanUpdateRequest) -> PlanOut:
        plan = db.scalar(select(Plan).where(Plan.id == plan_id))
        if not plan:
            raise AppError("Plan not found.", status_code=404, code="plan_not_found")
        if payload.name is not None:
            plan.name = payload.name.strip()
        if payload.description is not None:
            plan.description = payload.description.strip()
        if payload.price_mad_centimes is not None:
            plan.price_mad_centimes = payload.price_mad_centimes
        if payload.monthly_quota is not None:
            plan.monthly_quota = payload.monthly_quota
        if payload.features is not None:
            merged = dict(plan.features_json or {})
            merged.update(payload.features)
            plan.features_json = merged
        if payload.is_active is not None:
            plan.is_active = payload.is_active

        log_audit(
            db,
            actor_user_id=admin_user.id,
            action="admin.plan_updated",
            resource_type="plan",
            resource_id=plan.id,
            metadata={"code": plan.code, "price_mad_centimes": plan.price_mad_centimes, "monthly_quota": plan.monthly_quota},
        )
        db.commit()
        db.refresh(plan)
        return plan_to_out(plan)
