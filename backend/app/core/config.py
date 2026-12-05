from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: immopredict-maroc/
REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(REPO_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "ImmoPredict Maroc"
    ENVIRONMENT: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Database
    DATABASE_URL: str = f"sqlite:///{(REPO_ROOT / 'immopredict_dev.db').as_posix()}"

    # Security & JWT
    JWT_SECRET_KEY: str = "dev-only-jwt-secret-change-me-in-production-32bytes"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_EXPIRE_DAYS: int = 7
    CSRF_SECRET_KEY: str = "dev-only-csrf-secret-change-me-in-production-32bytes"
    COOKIE_SECURE: bool = False
    COOKIE_SAMESITE: str = "lax"
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # ML Artifacts & Dataset
    ML_ARTIFACT_PATH: str = str(REPO_ROOT / "ml_artifacts" / "immo_artifacts.pkl")
    ML_ARTIFACT_SHA256: str = "069a99e037a4190ef58dbb1c650763edb3daec01822e6f7125d43c77957e42d6"
    DATASET_PATH: str = str(REPO_ROOT / "data" / "data_national_immobilier.csv")
    MODEL_VERSION: str = "catboost-v1.0.0"

    # Payment Gateways
    PAYMENT_PROVIDER: str = "sandbox"
    PAYMENT_SANDBOX_ENABLED: bool = True
    PAYMENT_SANDBOX_SECRET: str = "sandbox-dev-hmac-secret-do-not-use-in-prod"

    PAYZONE_MERCHANT_ACCOUNT: str = ""
    PAYZONE_PAYWALL_SECRET: str = ""
    PAYZONE_API_URL: str = "https://payment.payzone.ma"
    PAYZONE_WEBHOOK_SECRET: str = ""

    CMI_CLIENT_ID: str = ""
    CMI_STORE_KEY: str = ""
    CMI_GATEWAY_URL: str = "https://payment.cmi.co.ma/fim/est3Dgate"

    FRONTEND_URL: str = "http://localhost:5173"
    BACKEND_PUBLIC_URL: str = "http://localhost:8000"

    # Rate limiting
    LOGIN_RATE_LIMIT_MAX_ATTEMPTS: int = 10
    LOGIN_RATE_LIMIT_WINDOW_SECONDS: int = 300
    API_RATE_LIMIT_PER_MINUTE: int = 120

    @field_validator("ENVIRONMENT")
    @classmethod
    def validate_env(cls, v: str) -> str:
        allowed = {"development", "test", "staging", "production"}
        if v.lower() not in allowed:
            raise ValueError(f"ENVIRONMENT must be one of {allowed}")
        return v.lower()

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
