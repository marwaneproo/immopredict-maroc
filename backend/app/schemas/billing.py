from datetime import datetime
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class PlanOut(BaseModel):
    id: str
    code: str
    name: str
    description: str
    price_mad_centimes: int
    price_mad: float
    monthly_quota: int
    features: Dict[str, Any]
    is_active: bool
    sort_order: int


class PlanUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=80)
    description: Optional[str] = Field(None, max_length=500)
    price_mad_centimes: Optional[int] = Field(None, ge=0, le=100_000_00)
    monthly_quota: Optional[int] = Field(None, ge=1, le=100_000)
    features: Optional[Dict[str, Any]] = None
    is_active: Optional[bool] = None


class SubscriptionOut(BaseModel):
    id: str
    plan: PlanOut
    status: str
    current_period_start: datetime
    current_period_end: datetime
    cancel_at_period_end: bool
    cancelled_at: Optional[datetime] = None
    renewal_mode: str
    estimates_used: int
    monthly_quota: int
    remaining_quota: int
    period_year_month: str


class CheckoutCreateRequest(BaseModel):
    plan_code: str = Field(..., min_length=2, max_length=32)
    provider: Optional[str] = Field(None, pattern="^(sandbox|payzone|cmi)$")


class CheckoutOut(BaseModel):
    payment_id: str
    merchant_reference: str
    provider: str
    amount_centimes: int
    amount_mad: float
    currency: str
    status: str
    checkout_url: Optional[str] = None
    gateway_form_fields: Optional[Dict[str, str]] = None
    sandbox_mode: bool = False
    message: str


class PaymentOut(BaseModel):
    id: str
    merchant_reference: str
    provider: str
    provider_payment_id: Optional[str] = None
    plan_code: str
    plan_name: str
    amount_centimes: int
    amount_mad: float
    currency: str
    status: str
    failure_reason: Optional[str] = None
    refunded_amount_centimes: int
    paid_at: Optional[datetime] = None
    created_at: datetime


class InvoiceOut(BaseModel):
    id: str
    invoice_number: str
    amount_centimes: int
    amount_mad: float
    currency: str
    status: str
    billing_name: str
    billing_email: str
    line_items: List[Dict[str, Any]]
    issued_at: datetime
    due_at: Optional[datetime] = None


class SandboxWebhookSimulateRequest(BaseModel):
    merchant_reference: str
    outcome: str = Field(..., pattern="^(succeeded|failed)$")
