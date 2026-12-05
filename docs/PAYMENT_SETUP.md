# Moroccan Payment Gateway Setup Guide

## 1. Moroccan Payment Landscape Findings

- **Stripe**: Not natively supported for Moroccan-registered companies billing in MAD with a Moroccan RIB, and cannot process domestic Moroccan CMI cards.
- **CMI (Centre Monétique Interbancaire)**: Primary Moroccan acquiring network supporting domestic CMI cards and international Visa/Mastercard in MAD via 3D-Secure hosted checkout and SHA-512 signed server-to-server callbacks. Automated card-on-file recurring charges require a dedicated tokenization/recurrence add-on approved by the acquiring bank.
- **Payzone Morocco**: Licensed Moroccan PSP supporting MAD and international cards via hosted paywall and HMAC-SHA256 callbacks, with optional tokenization subject to merchant agreement.

## 2. Implemented Architecture

The backend implements `app/payments/base.py` (`PaymentProvider` interface) with three providers:

1. **`SandboxTestProvider` (`PAYMENT_PROVIDER=sandbox`)**:
   - Enabled only when `ENVIRONMENT != production` and `PAYMENT_SANDBOX_ENABLED=true`.
   - Uses real HMAC-SHA256 signatures (`PAYMENT_SANDBOX_SECRET`) verified by `/api/v1/webhooks/payments/sandbox`.
   - Never activates paid plans without passing cryptographic signature verification and idempotency checks.
2. **`PayzoneProvider` (`PAYMENT_PROVIDER=payzone`)**:
   - Configure in `.env`:
     - `PAYZONE_MERCHANT_ACCOUNT`
     - `PAYZONE_PAYWALL_SECRET`
     - `PAYZONE_WEBHOOK_SECRET`
     - `PAYZONE_API_URL=https://payment.payzone.ma`
3. **`CMIProvider` (`PAYMENT_PROVIDER=cmi`)**:
   - Configure in `.env`:
     - `CMI_CLIENT_ID`
     - `CMI_STORE_KEY`
     - `CMI_GATEWAY_URL=https://payment.cmi.co.ma/fim/est3Dgate`

## 3. Renewal Workflow Without Automated Card-on-File

Because automated background card debits in Morocco require explicit bank tokenization clearance, subscriptions default to `renewal_mode="manual_invoice"`. When a 30-day period ends without renewal payment, the subscription transitions to `expired` and reverts entitlements to the `FREE` plan until a new checkout payment is confirmed via signed webhook.
