from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, Optional


@dataclass
class CheckoutInitiationResult:
    provider: str
    provider_payment_id: Optional[str]
    checkout_url: Optional[str]
    gateway_form_fields: Optional[Dict[str, str]] = None
    sandbox_mode: bool = False
    message: str = ""


@dataclass
class WebhookVerificationResult:
    signature_valid: bool
    event_id: str
    event_type: str
    merchant_reference: str
    provider_payment_id: Optional[str]
    outcome: str  # succeeded | failed | refunded
    failure_reason: Optional[str] = None
    raw_metadata: Dict[str, Any] = field(default_factory=dict)


class PaymentProvider(ABC):
    name: str

    @abstractmethod
    def is_configured(self) -> bool:
        ...

    @abstractmethod
    def initiate_checkout(
        self,
        *,
        merchant_reference: str,
        amount_centimes: int,
        currency: str,
        plan_code: str,
        plan_name: str,
        customer_email: str,
        customer_name: str,
    ) -> CheckoutInitiationResult:
        ...

    @abstractmethod
    def verify_webhook(
        self,
        *,
        headers: Dict[str, str],
        raw_body: bytes,
        payload: Dict[str, Any],
    ) -> WebhookVerificationResult:
        ...
