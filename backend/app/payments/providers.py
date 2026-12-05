import base64
import hashlib
import hmac
import json
from typing import Any, Dict

from app.core.config import get_settings
from app.core.errors import AppError
from app.payments.base import CheckoutInitiationResult, PaymentProvider, WebhookVerificationResult


class SandboxTestProvider(PaymentProvider):
    """
    Cryptographically signed sandbox gateway for development & QA.
    Never auto-activates subscriptions without a valid HMAC-SHA256 webhook.
    Disabled automatically in production.
    """

    name = "sandbox"

    def is_configured(self) -> bool:
        settings = get_settings()
        return settings.PAYMENT_SANDBOX_ENABLED and not settings.is_production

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
        if not self.is_configured():
            raise AppError("Sandbox payment gateway is disabled.", status_code=403, code="sandbox_disabled")
        settings = get_settings()
        checkout_url = f"{settings.FRONTEND_URL.rstrip('/')}/app/billing?sandbox_ref={merchant_reference}"
        return CheckoutInitiationResult(
            provider=self.name,
            provider_payment_id=f"sbx_{merchant_reference}",
            checkout_url=checkout_url,
            sandbox_mode=True,
            message="Sandbox checkout created. Complete payment via signed sandbox webhook verification.",
        )

    @staticmethod
    def sign_payload(raw_body: bytes) -> str:
        settings = get_settings()
        return hmac.new(
            settings.PAYMENT_SANDBOX_SECRET.encode("utf-8"),
            raw_body,
            hashlib.sha256,
        ).hexdigest()

    def verify_webhook(
        self,
        *,
        headers: Dict[str, str],
        raw_body: bytes,
        payload: Dict[str, Any],
    ) -> WebhookVerificationResult:
        if not self.is_configured():
            return WebhookVerificationResult(
                signature_valid=False,
                event_id=str(payload.get("event_id", "")),
                event_type=str(payload.get("event_type", "unknown")),
                merchant_reference=str(payload.get("merchant_reference", "")),
                provider_payment_id=payload.get("provider_payment_id"),
                outcome="failed",
                failure_reason="sandbox_disabled",
            )
        sig = headers.get("x-sandbox-signature") or headers.get("X-Sandbox-Signature") or ""
        expected = self.sign_payload(raw_body)
        valid = bool(sig) and hmac.compare_digest(sig.strip(), expected)
        outcome = str(payload.get("outcome", "failed"))
        return WebhookVerificationResult(
            signature_valid=valid,
            event_id=str(payload.get("event_id") or f"evt_{payload.get('merchant_reference', '')}_{outcome}"),
            event_type=str(payload.get("event_type") or f"payment.{outcome}"),
            merchant_reference=str(payload.get("merchant_reference", "")),
            provider_payment_id=payload.get("provider_payment_id"),
            outcome=outcome,
            failure_reason=payload.get("failure_reason"),
            raw_metadata=payload,
        )


class PayzoneProvider(PaymentProvider):
    """
    Payzone Morocco PSP integration (MAD + international Visa/Mastercard).
    Requires PAYZONE_MERCHANT_ACCOUNT, PAYZONE_PAYWALL_SECRET, and PAYZONE_WEBHOOK_SECRET.
    """

    name = "payzone"

    def is_configured(self) -> bool:
        settings = get_settings()
        return bool(settings.PAYZONE_MERCHANT_ACCOUNT and settings.PAYZONE_PAYWALL_SECRET)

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
        if not self.is_configured():
            raise AppError(
                "Payzone merchant credentials (PAYZONE_MERCHANT_ACCOUNT, PAYZONE_PAYWALL_SECRET) are not configured. "
                "See docs/PAYMENT_SETUP.md to provision Payzone Morocco.",
                status_code=503,
                code="provider_not_configured",
            )
        settings = get_settings()
        payload_obj = {
            "merchantAccount": settings.PAYZONE_MERCHANT_ACCOUNT,
            "timestamp": merchant_reference,
            "skin": "vps-1-vue",
            "customerId": customer_email,
            "customerName": customer_name,
            "orderId": merchant_reference,
            "price": f"{amount_centimes / 100:.2f}",
            "currency": currency,
            "description": f"ImmoPredict Maroc - {plan_name} ({plan_code})",
            "callbackUrl": f"{settings.BACKEND_PUBLIC_URL.rstrip('/')}/api/v1/webhooks/payments/payzone",
            "successUrl": f"{settings.FRONTEND_URL.rstrip('/')}/app/billing?status=success&ref={merchant_reference}",
            "failureUrl": f"{settings.FRONTEND_URL.rstrip('/')}/app/billing?status=failed&ref={merchant_reference}",
        }
        payload_json = json.dumps(payload_obj, separators=(",", ":"))
        signature = hmac.new(
            settings.PAYZONE_PAYWALL_SECRET.encode("utf-8"),
            payload_json.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return CheckoutInitiationResult(
            provider=self.name,
            provider_payment_id=None,
            checkout_url=f"{settings.PAYZONE_API_URL.rstrip('/')}/pwthree/launch",
            gateway_form_fields={"payload": payload_json, "signature": signature},
            sandbox_mode=False,
            message="Redirect to Payzone 3D-Secure hosted checkout.",
        )

    def verify_webhook(
        self,
        *,
        headers: Dict[str, str],
        raw_body: bytes,
        payload: Dict[str, Any],
    ) -> WebhookVerificationResult:
        settings = get_settings()
        secret = settings.PAYZONE_WEBHOOK_SECRET or settings.PAYZONE_PAYWALL_SECRET
        if not secret:
            return WebhookVerificationResult(
                signature_valid=False,
                event_id=str(payload.get("id", "")),
                event_type="payzone.unconfigured",
                merchant_reference=str(payload.get("orderId", "")),
                provider_payment_id=None,
                outcome="failed",
                failure_reason="Payzone webhook secret not configured",
            )
        sig = (
            headers.get("x-payzone-signature")
            or headers.get("X-Payzone-Signature")
            or headers.get("x-callback-signature")
            or ""
        )
        expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
        valid = bool(sig) and hmac.compare_digest(sig.strip().lower(), expected.lower())
        status_raw = str(payload.get("status", "")).upper()
        outcome = "succeeded" if status_raw in {"CHARGED", "APPROVED", "PAID"} else "failed"
        return WebhookVerificationResult(
            signature_valid=valid,
            event_id=str(payload.get("transactionId") or payload.get("id") or payload.get("orderId", "")),
            event_type=f"payzone.{status_raw.lower() or 'unknown'}",
            merchant_reference=str(payload.get("orderId", "")),
            provider_payment_id=str(payload.get("transactionId")) if payload.get("transactionId") else None,
            outcome=outcome,
            failure_reason=payload.get("message") if outcome != "succeeded" else None,
            raw_metadata=payload,
        )


class CMIProvider(PaymentProvider):
    """
    CMI (Centre Monetique Interbancaire) Morocco 3D-Secure gateway integration.
    Uses SHA-512 sorted parameter HASH verification per CMI e-commerce specification.
    """

    name = "cmi"

    def is_configured(self) -> bool:
        settings = get_settings()
        return bool(settings.CMI_CLIENT_ID and settings.CMI_STORE_KEY)

    @staticmethod
    def compute_cmi_hash(params: Dict[str, str], store_key: str) -> str:
        ignored = {"hash", "encoding"}
        sorted_keys = sorted(
            [k for k in params.keys() if k.lower() not in ignored],
            key=lambda s: s.lower(),
        )
        escaped_vals = []
        for k in sorted_keys:
            val = str(params[k] or "").replace("\\", "\\\\").replace("|", "\\|")
            escaped_vals.append(val)
        escaped_store = store_key.replace("\\", "\\\\").replace("|", "\\|")
        hash_input = "|".join(escaped_vals) + "|" + escaped_store
        digest = hashlib.sha512(hash_input.encode("utf-8")).digest()
        return base64.b64encode(digest).decode("utf-8")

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
        if not self.is_configured():
            raise AppError(
                "CMI merchant credentials (CMI_CLIENT_ID, CMI_STORE_KEY) are not configured. "
                "See docs/PAYMENT_SETUP.md for CMI bank onboarding.",
                status_code=503,
                code="provider_not_configured",
            )
        settings = get_settings()
        fields = {
            "clientid": settings.CMI_CLIENT_ID,
            "amount": f"{amount_centimes / 100:.2f}",
            "currency": "504" if currency.upper() == "MAD" else currency,
            "oid": merchant_reference,
            "okUrl": f"{settings.FRONTEND_URL.rstrip('/')}/app/billing?status=success&ref={merchant_reference}",
            "failUrl": f"{settings.FRONTEND_URL.rstrip('/')}/app/billing?status=failed&ref={merchant_reference}",
            "callbackUrl": f"{settings.BACKEND_PUBLIC_URL.rstrip('/')}/api/v1/webhooks/payments/cmi",
            "trantype": "PreAuth" if False else "Auth",
            "storetype": "3D_PAY_HOSTING",
            "lang": "fr",
            "email": customer_email,
            "BillToName": customer_name,
            "hashAlgorithm": "ver3",
            "encoding": "UTF-8",
            "rnd": merchant_reference,
        }
        fields["HASH"] = self.compute_cmi_hash(fields, settings.CMI_STORE_KEY)
        return CheckoutInitiationResult(
            provider=self.name,
            provider_payment_id=None,
            checkout_url=settings.CMI_GATEWAY_URL,
            gateway_form_fields=fields,
            sandbox_mode=False,
            message="Submit form fields to CMI 3D-Secure hosted payment page.",
        )

    def verify_webhook(
        self,
        *,
        headers: Dict[str, str],
        raw_body: bytes,
        payload: Dict[str, Any],
    ) -> WebhookVerificationResult:
        settings = get_settings()
        if not settings.CMI_STORE_KEY:
            return WebhookVerificationResult(
                signature_valid=False,
                event_id=str(payload.get("TransId") or payload.get("oid") or ""),
                event_type="cmi.unconfigured",
                merchant_reference=str(payload.get("oid", "")),
                provider_payment_id=None,
                outcome="failed",
                failure_reason="CMI store key not configured",
            )
        str_payload = {str(k): str(v) for k, v in payload.items()}
        received_hash = str_payload.get("HASH") or str_payload.get("hash") or ""
        expected_hash = self.compute_cmi_hash(str_payload, settings.CMI_STORE_KEY)
        valid = bool(received_hash) and hmac.compare_digest(received_hash, expected_hash)
        proc_code = str_payload.get("ProcReturnCode", "")
        outcome = "succeeded" if proc_code == "00" else "failed"
        return WebhookVerificationResult(
            signature_valid=valid,
            event_id=str(str_payload.get("TransId") or f"cmi_{str_payload.get('oid', '')}_{proc_code}"),
            event_type=f"cmi.proc_{proc_code or 'unknown'}",
            merchant_reference=str_payload.get("oid", ""),
            provider_payment_id=str_payload.get("TransId") or None,
            outcome=outcome,
            failure_reason=str_payload.get("ErrMsg") if outcome != "succeeded" else None,
            raw_metadata=payload,
        )


def get_payment_provider(provider_name: str) -> PaymentProvider:
    providers: Dict[str, PaymentProvider] = {
        "sandbox": SandboxTestProvider(),
        "payzone": PayzoneProvider(),
        "cmi": CMIProvider(),
    }
    key = provider_name.lower().strip()
    if key not in providers:
        raise AppError(f"Unsupported payment provider '{provider_name}'.", status_code=400, code="invalid_provider")
    return providers[key]
