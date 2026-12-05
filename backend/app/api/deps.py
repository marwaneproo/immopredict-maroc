from typing import Optional
from fastapi import Cookie, Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.rate_limit import rate_limiter
from app.core.security import decode_access_token, verify_csrf_token
from app.models import User


def get_client_ip(request: Request) -> str:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def enforce_api_rate_limit(request: Request) -> None:
    settings = get_settings()
    ip = get_client_ip(request)
    allowed, retry_after = rate_limiter.check(f"api:{ip}", settings.API_RATE_LIMIT_PER_MINUTE, 60)
    if not allowed:
        raise AppError(
            "Too many requests. Please slow down.",
            status_code=429,
            code="rate_limited",
            details={"retry_after_seconds": retry_after},
        )


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(default=None),
    access_token_cookie: Optional[str] = Cookie(default=None, alias="access_token"),
    csrf_cookie: Optional[str] = Cookie(default=None, alias="csrf_token"),
    x_csrf_token: Optional[str] = Header(default=None, alias="X-CSRF-Token"),
) -> User:
    token: Optional[str] = None
    using_cookie = False

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif access_token_cookie:
        token = access_token_cookie
        using_cookie = True

    if not token:
        raise AppError("Authentication required.", status_code=401, code="not_authenticated")

    # Enforce CSRF protection for cookie-authenticated state-changing requests
    if using_cookie and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if not csrf_cookie or not x_csrf_token or csrf_cookie != x_csrf_token or not verify_csrf_token(x_csrf_token):
            raise AppError("Invalid or missing CSRF token.", status_code=403, code="csrf_failed")

    payload = decode_access_token(token)
    if not payload or not payload.get("sub"):
        raise AppError("Invalid or expired token.", status_code=401, code="invalid_token")

    user = db.scalar(
        select(User).options(joinedload(User.role)).where(User.id == payload["sub"])
    )
    if not user:
        raise AppError("User account not found.", status_code=401, code="user_not_found")
    if not user.is_active:
        raise AppError("Account has been suspended.", status_code=403, code="account_suspended")
    return user


def require_admin(current_user: User = Depends(get_current_user)) -> User:
    if not current_user.role or current_user.role.name != "ADMIN":
        raise AppError("Administrator privileges required.", status_code=403, code="forbidden")
    return current_user
