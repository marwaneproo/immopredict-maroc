import json

from app.payments.providers import SandboxTestProvider
from tests.conftest import create_admin_user


def _sample_property():
    return {
        "ville": "Rabat",
        "quartier": "Agdal",
        "type_bien": "Appartement",
        "standing": "Haut standing",
        "superficie": 120,
        "nb_chambres": 3,
        "nb_salles_bain": 2,
        "etage": 3,
        "parking": True,
        "ascenseur": True,
        "terrasse": False,
    }


def test_quota_enforcement_webhook_verification_pdf_and_admin_rbac(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={"email": "quota@example.ma", "password": "Password123!", "full_name": "Quota Tester"},
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # FREE plan allows 3 estimates per month
    pred_ids = []
    for _ in range(3):
        r = client.post("/api/v1/predictions", json=_sample_property(), headers=headers)
        assert r.status_code == 201, r.text
        pred_ids.append(r.json()["id"])

    # 4th request must be blocked server-side with quota_exceeded
    r4 = client.post("/api/v1/predictions", json=_sample_property(), headers=headers)
    assert r4.status_code == 403
    assert r4.json()["code"] == "quota_exceeded"

    # PDF export blocked on FREE plan
    pdf_free = client.post(f"/api/v1/reports/{pred_ids[0]}/pdf", headers=headers)
    assert pdf_free.status_code == 403
    assert pdf_free.json()["code"] == "feature_requires_upgrade"

    # Regular user CANNOT access admin endpoints
    admin_attempt = client.get("/api/v1/admin/overview", headers=headers)
    assert admin_attempt.status_code == 403

    # Initiate PRO checkout
    chk = client.post("/api/v1/billing/checkout", json={"plan_code": "PRO", "provider": "sandbox"}, headers=headers)
    assert chk.status_code == 201, chk.text
    merchant_ref = chk.json()["merchant_reference"]
    assert chk.json()["status"] == "pending"

    # Forged webhook signature MUST fail and NOT activate subscription
    forged = client.post(
        "/api/v1/webhooks/payments/sandbox",
        json={"event_id": "forged_1", "merchant_reference": merchant_ref, "outcome": "succeeded"},
        headers={"X-Sandbox-Signature": "deadbeef"},
    )
    assert forged.status_code == 401

    # Subscription is still FREE
    sub_before = client.get("/api/v1/billing/subscription", headers=headers).json()
    assert sub_before["plan"]["code"] == "FREE"

    # Valid signed webhook activates PRO subscription & creates invoice
    event_body = {
        "event_id": "evt_valid_001",
        "event_type": "payment.succeeded",
        "merchant_reference": merchant_ref,
        "provider_payment_id": "sbx_tx_001",
        "outcome": "succeeded",
    }
    raw = json.dumps(event_body, separators=(",", ":")).encode("utf-8")
    sig = SandboxTestProvider.sign_payload(raw)
    ok_hook = client.post(
        "/api/v1/webhooks/payments/sandbox",
        content=raw,
        headers={"Content-Type": "application/json", "X-Sandbox-Signature": sig},
    )
    assert ok_hook.status_code == 200
    assert ok_hook.json()["payment_status"] == "succeeded"

    # Duplicate webhook delivery is idempotent
    dup_hook = client.post(
        "/api/v1/webhooks/payments/sandbox",
        content=raw,
        headers={"Content-Type": "application/json", "X-Sandbox-Signature": sig},
    )
    assert dup_hook.status_code == 200
    assert dup_hook.json()["status"] == "ignored_duplicate"

    # Subscription is now PRO with 100 quota
    sub_after = client.get("/api/v1/billing/subscription", headers=headers).json()
    assert sub_after["plan"]["code"] == "PRO"
    assert sub_after["monthly_quota"] == 100

    # Invoice & payment history exist
    invs = client.get("/api/v1/billing/invoices", headers=headers).json()
    assert len(invs) == 1
    assert invs[0]["status"] == "paid"

    # Now 4th estimation succeeds and PDF report generation succeeds
    r4_pro = client.post("/api/v1/predictions", json=_sample_property(), headers=headers)
    assert r4_pro.status_code == 201

    pdf_pro = client.post(f"/api/v1/reports/{pred_ids[0]}/pdf", headers=headers)
    assert pdf_pro.status_code == 200
    assert pdf_pro.headers["content-type"] == "application/pdf"
    assert pdf_pro.content.startswith(b"%PDF-")

    # Admin login & administration checks
    create_admin_user("admin@immopredict.ma", "AdminPass123!")
    adm_login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@immopredict.ma", "password": "AdminPass123!"},
    )
    assert adm_login.status_code == 200
    adm_headers = {"Authorization": f"Bearer {adm_login.json()['access_token']}"}

    ov = client.get("/api/v1/admin/overview", headers=adm_headers)
    assert ov.status_code == 200
    assert ov.json()["kpis"]["paid_users"] >= 1
    assert ov.json()["kpis"]["monthly_revenue_mad"] >= 99.0

    # Admin updates PRO plan quota
    plans = client.get("/api/v1/admin/plans", headers=adm_headers).json()
    pro_id = next(p["id"] for p in plans if p["code"] == "PRO")
    upd = client.patch(
        f"/api/v1/admin/plans/{pro_id}",
        json={"monthly_quota": 150},
        headers=adm_headers,
    )
    assert upd.status_code == 200
    assert upd.json()["monthly_quota"] == 150
