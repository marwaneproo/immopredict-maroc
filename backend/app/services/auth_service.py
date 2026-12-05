from datetime import timedelta
from typing import Optional, Tuple

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.rate_limit import rate_limiter
from app.core.security import (
    create_access_token,
    generate_csrf_token,
    generate_secure_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.core.seed import default_period_bounds
from app.models import Plan, RefreshSession, Role, Subscription, UsageRecord, User, VerificationToken
from app.schemas.auth import RegisterRequest, UserOut, UserUpdateRequest
from app.services.audit_service import log_audit


def current_year_month() -> str:
    return utcnow().strftime("%Y-%m")


def user_to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        company=user.company,
        role=user.role.name if user.role else "USER",
        is_active=user.is_active,
        is_verified=user.is_verified,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


class AuthService:
    @staticmethod
    def register(db: Session, payload: RegisterRequest, ip_address: Optional[str] = None) -> Tuple[User, str, str, str, str]:
        email = payload.email.lower().strip()
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            raise AppError("An account with this email already exists.", status_code=409, code="email_exists")

        user_role = db.scalar(select(Role).where(Role.name == "USER"))
        free_plan = db.scalar(select(Plan).where(Plan.code == "FREE"))
        if not user_role or not free_plan:
            raise AppError("Platform defaults not seeded.", status_code=500, code="system_not_seeded")

        user = User(
            email=email,
            hashed_password=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            company=payload.company.strip() if payload.company else None,
            role_id=user_role.id,
            is_active=True,
            is_verified=False,
        )
        db.add(user)
        db.flush()

        start, end = default_period_bounds()
        sub = Subscription(
            user_id=user.id,
            plan_id=free_plan.id,
            status="active",
            current_period_start=start,
            current_period_end=end,
            renewal_mode="manual_invoice",
        )
        db.add(sub)

        usage = UsageRecord(
            user_id=user.id,
            period_year_month=current_year_month(),
            estimates_used=0,
            quota_limit_snapshot=free_plan.monthly_quota,
        )
        db.add(usage)

        raw_verify_token = generate_secure_token(24)
        db.add(
            VerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw_verify_token),
                purpose="verify_email",
                expires_at=utcnow() + timedelta(hours=24),
            )
        )

        raw_refresh, access_token, csrf_token = AuthService._create_session_tokens(
            db, user, role_name=user_role.name, ip_address=ip_address, user_agent=None
        )
        log_audit(
            db,
            actor_user_id=user.id,
            action="user.registered",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
            metadata={"email": email},
        )
        db.commit()
        user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == user.id))
        assert user is not None
        return user, access_token, raw_refresh, csrf_token, raw_verify_token

    @staticmethod
    def _create_session_tokens(
        db: Session,
        user: User,
        role_name: str,
        ip_address: Optional[str],
        user_agent: Optional[str],
    ) -> Tuple[str, str, str]:
        settings = get_settings()
        raw_refresh = generate_secure_token(32)
        session = RefreshSession(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=utcnow() + timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
            ip_address=ip_address,
            user_agent=(user_agent or "")[:250] or None,
        )
        db.add(session)
        access_token = create_access_token(user.id, user.email, role_name)
        csrf_token = generate_csrf_token()
        return raw_refresh, access_token, csrf_token

    @staticmethod
    def login(
        db: Session, email: str, password: str, ip_address: Optional[str], user_agent: Optional[str]
    ) -> Tuple[User, str, str, str]:
        settings = get_settings()
        norm_email = email.lower().strip()
        rate_key = f"login:{ip_address or 'unknown'}:{norm_email}"
        allowed, retry_after = rate_limiter.check(
            rate_key, settings.LOGIN_RATE_LIMIT_MAX_ATTEMPTS, settings.LOGIN_RATE_LIMIT_WINDOW_SECONDS
        )
        if not allowed:
            raise AppError(
                f"Too many login attempts. Try again in {retry_after} seconds.",
                status_code=429,
                code="login_rate_limited",
                details={"retry_after_seconds": retry_after},
            )

        user = db.scalar(select(User).options(joinedload(User.role)).where(User.email == norm_email))
        if not user or not verify_password(password, user.hashed_password):
            raise AppError("Invalid email or password.", status_code=401, code="invalid_credentials")
        if not user.is_active:
            raise AppError("Account has been suspended.", status_code=403, code="account_suspended")

        user.last_login_at = utcnow()
        raw_refresh, access_token, csrf_token = AuthService._create_session_tokens(
            db, user, role_name=user.role.name, ip_address=ip_address, user_agent=user_agent
        )
        log_audit(
            db,
            actor_user_id=user.id,
            action="user.login",
            resource_type="user",
            resource_id=user.id,
            ip_address=ip_address,
        )
        db.commit()
        db.refresh(user)
        return user, access_token, raw_refresh, csrf_token

    @staticmethod
    def refresh(
        db: Session, raw_refresh_token: Optional[str], ip_address: Optional[str], user_agent: Optional[str]
    ) -> Tuple[User, str, str, str]:
        if not raw_refresh_token:
            raise AppError("Missing refresh token.", status_code=401, code="missing_refresh_token")

        t_hash = hash_token(raw_refresh_token)
        session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == t_hash))
        if not session or session.revoked_at is not None:
            raise AppError("Refresh session is invalid or revoked.", status_code=401, code="invalid_refresh_token")

        exp = session.expires_at
        if exp.tzinfo is None:
            from datetime import timezone
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= utcnow():
            raise AppError("Refresh session has expired.", status_code=401, code="expired_refresh_token")

        user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == session.user_id))
        if not user or not user.is_active:
            raise AppError("Account unavailable.", status_code=403, code="account_unavailable")

        # Rotate refresh token
        session.revoked_at = utcnow()
        new_refresh, access_token, csrf_token = AuthService._create_session_tokens(
            db, user, role_name=user.role.name, ip_address=ip_address, user_agent=user_agent
        )
        db.commit()
        return user, access_token, new_refresh, csrf_token

    @staticmethod
    def logout(db: Session, raw_refresh_token: Optional[str]) -> None:
        if not raw_refresh_token:
            return
        t_hash = hash_token(raw_refresh_token)
        session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == t_hash))
        if session and session.revoked_at is None:
            session.revoked_at = utcnow()
            db.commit()

    @staticmethod
    def verify_email(db: Session, raw_token: str) -> User:
        t_hash = hash_token(raw_token)
        record = db.scalar(
            select(VerificationToken).where(
                VerificationToken.token_hash == t_hash,
                VerificationToken.purpose == "verify_email",
            )
        )
        if not record or record.used_at is not None:
            raise AppError("Invalid or already used verification token.", status_code=400, code="invalid_token")
        exp = record.expires_at
        if exp.tzinfo is None:
            from datetime import timezone
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= utcnow():
            raise AppError("Verification token has expired.", status_code=400, code="expired_token")

        user = db.scalar(select(User).options(joinedload(User.role)).where(User.id == record.user_id))
        if not user:
            raise AppError("User not found.", status_code=404, code="user_not_found")
        user.is_verified = True
        record.used_at = utcnow()
        log_audit(db, actor_user_id=user.id, action="user.email_verified", resource_type="user", resource_id=user.id)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def request_password_reset(db: Session, email: str) -> Optional[str]:
        norm_email = email.lower().strip()
        user = db.scalar(select(User).where(User.email == norm_email))
        if not user:
            return None
        raw_token = generate_secure_token(24)
        db.add(
            VerificationToken(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                purpose="reset_password",
                expires_at=utcnow() + timedelta(hours=2),
            )
        )
        log_audit(db, actor_user_id=user.id, action="user.password_reset_requested", resource_type="user", resource_id=user.id)
        db.commit()
        return raw_token

    @staticmethod
    def confirm_password_reset(db: Session, raw_token: str, new_password: str) -> None:
        t_hash = hash_token(raw_token)
        record = db.scalar(
            select(VerificationToken).where(
                VerificationToken.token_hash == t_hash,
                VerificationToken.purpose == "reset_password",
            )
        )
        if not record or record.used_at is not None:
            raise AppError("Invalid or already used reset token.", status_code=400, code="invalid_token")
        exp = record.expires_at
        if exp.tzinfo is None:
            from datetime import timezone
            exp = exp.replace(tzinfo=timezone.utc)
        if exp <= utcnow():
            raise AppError("Password reset token has expired.", status_code=400, code="expired_token")

        user = db.scalar(select(User).where(User.id == record.user_id))
        if not user:
            raise AppError("User not found.", status_code=404, code="user_not_found")

        user.hashed_password = hash_password(new_password)
        record.used_at = utcnow()
        # Revoke all active refresh sessions
        sessions = db.scalars(
            select(RefreshSession).where(RefreshSession.user_id == user.id, RefreshSession.revoked_at.is_(None))
        ).all()
        now = utcnow()
        for s in sessions:
            s.revoked_at = now
        log_audit(db, actor_user_id=user.id, action="user.password_reset_completed", resource_type="user", resource_id=user.id)
        db.commit()

    @staticmethod
    def update_profile(db: Session, user: User, payload: UserUpdateRequest) -> User:
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
        if payload.phone is not None:
            user.phone = payload.phone.strip() or None
        if payload.company is not None:
            user.company = payload.company.strip() or None
        log_audit(db, actor_user_id=user.id, action="user.profile_updated", resource_type="user", resource_id=user.id)
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
        if not verify_password(current_password, user.hashed_password):
            raise AppError("Current password is incorrect.", status_code=400, code="invalid_password")
        user.hashed_password = hash_password(new_password)
        log_audit(db, actor_user_id=user.id, action="user.password_changed", resource_type="user", resource_id=user.id)
        db.commit()

    @staticmethod
    def delete_account(db: Session, user: User) -> None:
        log_audit(
            db,
            actor_user_id=None,
            action="user.account_deleted",
            resource_type="user",
            resource_id=user.id,
            metadata={"email": user.email},
        )
        db.delete(user)
        db.commit()
