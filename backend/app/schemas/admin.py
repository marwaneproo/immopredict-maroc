from datetime import datetime
from typing import Any, Dict, Optional
from pydantic import BaseModel, Field


class AdminUserOut(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    is_verified: bool
    plan_code: str
    subscription_status: str
    estimates_used_this_month: int
    total_predictions: int
    created_at: datetime
    last_login_at: Optional[datetime] = None


class AdminUserStatusRequest(BaseModel):
    is_active: bool


class AdminSettingUpdateRequest(BaseModel):
    value: Dict[str, Any]
    description: Optional[str] = Field(None, max_length=255)
