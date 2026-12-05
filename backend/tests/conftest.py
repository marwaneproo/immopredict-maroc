import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TEMP_DIR = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
_TEST_DB_PATH = Path(_TEMP_DIR.name) / "test_immopredict.db"

os.environ["ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["JWT_SECRET_KEY"] = "test-jwt-secret-key-at-least-32-bytes-long"
os.environ["CSRF_SECRET_KEY"] = "test-csrf-secret-key-at-least-32-bytes-long"
os.environ["PAYMENT_PROVIDER"] = "sandbox"
os.environ["PAYMENT_SANDBOX_ENABLED"] = "true"
os.environ["PAYMENT_SANDBOX_SECRET"] = "test-sandbox-hmac-secret"

from app.core.config import get_settings  # noqa: E402
from app.core.database import Base, SessionLocal, engine  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402
from app.core.seed import seed_defaults  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Role, User  # noqa: E402

get_settings.cache_clear()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c
    engine.dispose()


@pytest.fixture(autouse=True)
def clean_state():
    rate_limiter.reset()
    yield


def create_admin_user(email: str = "admin@immopredict.ma", password: str = "AdminPass123!") -> str:
    db = SessionLocal()
    try:
        Base.metadata.create_all(bind=engine)
        seed_defaults(db)
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            return existing.id
        admin_role = db.query(Role).filter(Role.name == "ADMIN").first()
        assert admin_role is not None
        user = User(
            email=email,
            hashed_password=hash_password(password),
            full_name="Platform Admin",
            role_id=admin_role.id,
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return user.id
    finally:
        db.close()
