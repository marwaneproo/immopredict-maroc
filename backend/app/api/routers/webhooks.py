import json
from typing import Any, Dict

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import AppError
from app.services.billing_service import BillingService

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/payments/{provider}")
async def payment_webhook(
    provider: str,
    request: Request,
    db: Session = Depends(get_db),
):
    raw_body = await request.body()
    content_type = request.headers.get("content-type", "")
    payload: Dict[str, Any] = {}

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form = await request.form()
        payload = {k: str(v) for k, v in form.items()}
    else:
        try:
            payload = json.loads(raw_body.decode("utf-8")) if raw_body else {}
        except Exception as exc:
            raise AppError("Invalid webhook JSON payload.", status_code=400, code="invalid_payload") from exc

    headers = {k.lower(): v for k, v in request.headers.items()}
    return BillingService.process_webhook(
        db,
        provider_name=provider,
        headers=headers,
        raw_body=raw_body,
        payload=payload,
    )
