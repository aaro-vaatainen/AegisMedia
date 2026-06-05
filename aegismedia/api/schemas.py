from __future__ import annotations

from pydantic import BaseModel, Field


class UserDataRequest(BaseModel):
    user_id: str = Field(min_length=1)


class DeleteUserDataRequest(UserDataRequest):
    deletion_pending_days: int | None = Field(default=None, ge=0)
    issue_recovery_bundle: bool = True


class RestoreUserDataRequest(UserDataRequest):
    recovery_bundle: str | None = None


class ReviewDecisionRequest(BaseModel):
    admin_note: str | None = None
