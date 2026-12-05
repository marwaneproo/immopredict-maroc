import secrets
from typing import Any, Dict, List

from sqlalchemy import desc, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import utcnow
from app.models import Invoice, Payment, PaymentWebhookEvent, Plan, Subscription, User
from app.payments import get_payment_provider
from app.schemas.billing import CheckoutOut, InvoiceOut, PaymentOut
from app.services.audit_service import log_audit
from app.services.subscription_service import SubscriptionService


class BillingService:
    @staticmethod
    def create_checkout(
        db: Session,
        user: User,
        plan_code: str,
        provider_name: str | None = None,
    ) -> CheckoutOut:
        settings = get_settings()
        target_provider_name = (provider_name or settings.PAYMENT_PROVIDER).lower().strip()
        provider = get_payment_provider(target_provider_name)

        plan = db.scalar(
            select(Plan).where(Plan.code == plan_code.upper().strip(), Plan.is_active.is_(True))
        )
        if not plan:
            raise AppError("Subscription plan not found or inactive.", status_code=404, code="plan_not_found")
        if plan.price_mad_centimes <= 0:
            raise AppError("The Free plan does not require payment checkout.", status_code=400, code="free_plan_no_checkout")

        merchant_ref = f"IMMO-{utcnow().strftime('%Y%m%d%H%M%S')}-{secrets.token_hex(3).upper()}"
        init_res = provider.initiate_checkout(
            merchant_reference=merchant_ref,
            amount_centimes=plan.price_mad_centimes,
            currency="MAD",
            plan_code=plan.code,
            plan_name=plan.name,
            customer_email=user.email,
            customer_name=user.full_name,
        )

        sub, _, _ = SubscriptionService.get_effective_subscription(db, user.id)
        payment = Payment(
            user_id=user.id,
            subscription_id=sub.id,
            plan_id=plan.id,
            provider=init_res.provider,
            provider_payment_id=init_res.provider_payment_id,
            merchant_reference=merchant_ref,
            amount_centimes=plan.price_mad_centimes,
            currency="MAD",
            status="pending",
            checkout_url=init_res.checkout_url,
        )
        db.add(payment)
        log_audit(
            db,
            actor_user_id=user.id,
            action="payment.checkout_initiated",
            resource_type="payment",
            resource_id=merchant_ref,
            metadata={"plan_code": plan.code, "provider": init_res.provider, "amount_centimes": plan.price_mad_centimes},
        )
        db.commit()
        db.refresh(payment)

        return CheckoutOut(
            payment_id=payment.id,
            merchant_reference=payment.merchant_reference,
            provider=payment.provider,
            amount_centimes=payment.amount_centimes,
            amount_mad=round(payment.amount_centimes / 100.0, 2),
            currency=payment.currency,
            status=payment.status,
            checkout_url=init_res.checkout_url,
            gateway_form_fields=init_res.gateway_form_fields,
            sandbox_mode=init_res.sandbox_mode,
            message=init_res.message,
        )

    @staticmethod
    def process_webhook(
        db: Session,
        *,
        provider_name: str,
        headers: Dict[str, str],
        raw_body: bytes,
        payload: Dict[str, Any],
    ) -> Dict[str, Any]:
        provider = get_payment_provider(provider_name)
        ver = provider.verify_webhook(headers=headers, raw_body=raw_body, payload=payload)

        if not ver.signature_valid:
            # Record failed signature attempt for security auditing, do NOT modify payment/subscription
            db.add(
                PaymentWebhookEvent(
                    provider=provider.name,
                    event_id=f"invalid_{secrets.token_hex(8)}",
                    event_type=ver.event_type or "invalid_signature",
                    signature_valid=False,
                    payload_json=payload,
                    status="failed",
                    error_message="Invalid webhook cryptographic signature",
                    processed_at=utcnow(),
                )
            )
            db.commit()
            raise AppError("Webhook signature verification failed.", status_code=401, code="invalid_webhook_signature")

        # Idempotency check
        existing_evt = db.scalar(
            select(PaymentWebhookEvent).where(
                PaymentWebhookEvent.provider == provider.name,
                PaymentWebhookEvent.event_id == ver.event_id,
            )
        )
        if existing_evt:
            return {
                "status": "ignored_duplicate",
                "event_id": ver.event_id,
                "merchant_reference": ver.merchant_reference,
            }

        payment = db.scalar(
            select(Payment).where(Payment.merchant_reference == ver.merchant_reference)
        )
        if not payment:
            raise AppError("Payment reference not found.", status_code=404, code="payment_not_found")

        evt = PaymentWebhookEvent(
            provider=provider.name,
            event_id=ver.event_id,
            event_type=ver.event_type,
            signature_valid=True,
            payload_json=payload,
            status="processed",
            processed_at=utcnow(),
        )
        db.add(evt)

        try:
            db.flush()
        except IntegrityError:
            db.rollback()
            return {"status": "ignored_duplicate", "event_id": ver.event_id}

        if payment.status == "succeeded":
            db.commit()
            return {
                "status": "already_succeeded",
                "event_id": ver.event_id,
                "merchant_reference": payment.merchant_reference,
            }

        if ver.provider_payment_id:
            payment.provider_payment_id = ver.provider_payment_id

        if ver.outcome == "succeeded":
            payment.status = "succeeded"
            payment.paid_at = utcnow()
            payment.failure_reason = None

            plan = db.scalar(select(Plan).where(Plan.id == payment.plan_id))
            user = db.scalar(select(User).where(User.id == payment.user_id))
            if not plan or not user:
                raise AppError("Associated plan or user missing.", status_code=500, code="integrity_error")

            sub = SubscriptionService.activate_paid_plan(
                db,
                user_id=user.id,
                plan=plan,
                renewal_mode="manual_invoice",
            )
            payment.subscription_id = sub.id

            inv_num = f"INV-{utcnow().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
            db.add(
                Invoice(
                    invoice_number=inv_num,
                    user_id=user.id,
                    payment_id=payment.id,
                    subscription_id=sub.id,
                    amount_centimes=payment.amount_centimes,
                    currency=payment.currency,
                    status="paid",
                    billing_name=user.full_name,
                    billing_email=user.email,
                    line_items_json=[
                        {
                            "description": f"ImmoPredict Maroc {plan.name} Subscription (30 days)",
                            "plan_code": plan.code,
                            "quantity": 1,
                            "unit_price_centimes": payment.amount_centimes,
                            "total_centimes": payment.amount_centimes,
                        }
                    ],
                    issued_at=utcnow(),
                )
            )
            log_audit(
                db,
                actor_user_id=user.id,
                action="subscription.activated_via_webhook",
                resource_type="subscription",
                resource_id=sub.id,
                metadata={"plan_code": plan.code, "merchant_reference": payment.merchant_reference, "invoice": inv_num},
            )
        else:
            payment.status = "failed"
            payment.failure_reason = ver.failure_reason or "Payment declined by gateway"
            log_audit(
                db,
                actor_user_id=payment.user_id,
                action="payment.failed",
                resource_type="payment",
                resource_id=payment.id,
                metadata={"merchant_reference": payment.merchant_reference, "reason": payment.failure_reason},
            )

        db.commit()
        return {
            "status": "processed",
            "payment_status": payment.status,
            "event_id": ver.event_id,
            "merchant_reference": payment.merchant_reference,
        }

    @staticmethod
    def list_user_payments(db: Session, user: User) -> List[PaymentOut]:
        rows = db.scalars(
            select(Payment)
            .where(Payment.user_id == user.id)
            .order_by(desc(Payment.created_at))
        ).all()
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

    @staticmethod
    def list_user_invoices(db: Session, user: User) -> List[InvoiceOut]:
        rows = db.scalars(
            select(Invoice)
            .where(Invoice.user_id == user.id)
            .order_by(desc(Invoice.issued_at))
        ).all()
        return [
            InvoiceOut(
                id=inv.id,
                invoice_number=inv.invoice_number,
                amount_centimes=inv.amount_centimes,
                amount_mad=round(inv.amount_centimes / 100.0, 2),
                currency=inv.currency,
                status=inv.status,
                billing_name=inv.billing_name,
                billing_email=inv.billing_email,
                line_items=list(inv.line_items_json or []),
                issued_at=inv.issued_at,
                due_at=inv.due_at,
            )
            for inv in rows
        ]

    @staticmethod
    def admin_record_refund(db: Session, admin_user: User, payment_id: str, reason: str = "Admin refund") -> PaymentOut:
        payment = db.scalar(select(Payment).where(Payment.id == payment_id))
        if not payment:
            raise AppError("Payment not found.", status_code=404, code="payment_not_found")
        if payment.status != "succeeded":
            raise AppError("Only succeeded payments can be marked refunded.", status_code=400, code="cannot_refund")

        payment.status = "refunded"
        payment.refunded_amount_centimes = payment.amount_centimes
        payment.failure_reason = reason

        inv = db.scalar(select(Invoice).where(Invoice.payment_id == payment.id))
        if inv:
            inv.status = "refunded"

        if payment.subscription_id:
            sub = db.scalar(select(Subscription).where(Subscription.id == payment.subscription_id))
            if sub:
                sub.status = "cancelled"
                sub.cancelled_at = utcnow()

        log_audit(
            db,
            actor_user_id=admin_user.id,
            action="admin.payment_refunded",
            resource_type="payment",
            resource_id=payment.id,
            metadata={"merchant_reference": payment.merchant_reference, "reason": reason},
        )
        db.commit()
        plan = db.scalar(select(Plan).where(Plan.id == payment.plan_id))
        return PaymentOut(
            id=payment.id,
            merchant_reference=payment.merchant_reference,
            provider=payment.provider,
            provider_payment_id=payment.provider_payment_id,
            plan_code=plan.code if plan else "",
            plan_name=plan.name if plan else "",
            amount_centimes=payment.amount_centimes,
            amount_mad=round(payment.amount_centimes / 100.0, 2),
            currency=payment.currency,
            status=payment.status,
            failure_reason=payment.failure_reason,
            refunded_amount_centimes=payment.refunded_amount_centimes,
            paid_at=payment.paid_at,
            created_at=payment.created_at,
        )
