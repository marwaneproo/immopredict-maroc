import json
import secrets
from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.models import User
from app.payments.providers import SandboxTestProvider
from app.schemas.billing import (
    CheckoutCreateRequest,
    CheckoutOut,
    InvoiceOut,
    PaymentOut,
    PlanOut,
    SandboxWebhookSimulateRequest,
    SubscriptionOut,
)
from app.services.billing_service import BillingService
from app.services.subscription_service import SubscriptionService, plan_to_out

router = APIRouter(prefix="/billing", tags=["Subscriptions & Billing"])


@router.get("/plans", response_model=List[PlanOut])
def list_plans(db: Session = Depends(get_db)):
    return [plan_to_out(p) for p in SubscriptionService.list_plans(db)]


@router.get("/subscription", response_model=SubscriptionOut)
def get_my_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sub, effective_plan, usage = SubscriptionService.get_effective_subscription(db, current_user.id)
    db.commit()
    return SubscriptionService.to_out(sub, effective_plan, usage)


@router.post("/checkout", response_model=CheckoutOut, status_code=status.HTTP_201_CREATED)
def create_checkout(
    payload: CheckoutCreateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return BillingService.create_checkout(db, current_user, payload.plan_code, payload.provider)


@router.post("/subscription/cancel", response_model=SubscriptionOut)
def cancel_subscription(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return SubscriptionService.cancel_subscription(db, current_user)


@router.get("/payments", response_model=List[PaymentOut])
def list_my_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return BillingService.list_user_payments(db, current_user)


@router.get("/invoices", response_model=List[InvoiceOut])
def list_my_invoices(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return BillingService.list_user_invoices(db, current_user)


@router.post("/sandbox/simulate-webhook")
def trigger_signed_sandbox_webhook(
    payload: SandboxWebhookSimulateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Development/QA sandbox endpoint: signs a webhook payload with HMAC-SHA256
    and processes it through the exact cryptographic webhook handler.
    Disabled in production.
    """
    settings = get_settings()
    if settings.is_production or not settings.PAYMENT_SANDBOX_ENABLED:
        raise AppError("Sandbox mode is disabled.", status_code=403, code="sandbox_disabled")

    # Verify payment belongs to current user (or user is admin)
    user_payments = {p.merchant_reference for p in BillingService.list_user_payments(db, current_user)}
    is_admin = current_user.role and current_user.role.name == "ADMIN"
    if not is_admin and payload.merchant_reference not in user_payments:
        raise AppError("Payment reference not found for your account.", status_code=404, code="payment_not_found")

    event_body = {
        "event_id": f"sbx_evt_{secrets.token_hex(6)}",
        "event_type": f"payment.{payload.outcome}",
        "merchant_reference": payload.merchant_reference,
        "provider_payment_id": f"sbx_pay_{secrets.token_hex(6)}",
        "outcome": payload.outcome,
        "failure_reason": "Simulated sandbox card decline" if payload.outcome == "failed" else None,
    }
    raw_bytes = json.dumps(event_body, separators=(",", ":")).encode("utf-8")
    sig = SandboxTestProvider.sign_payload(raw_bytes)
    return BillingService.process_webhook(
        db,
        provider_name="sandbox",
        headers={"x-sandbox-signature": sig},
        raw_body=raw_bytes,
        payload=event_body,
    )
