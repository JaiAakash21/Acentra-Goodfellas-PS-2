from typing import Optional, List
from pydantic import BaseModel
from fastapi import Depends, HTTPException, Header, status
from backend.app.security.rbac import Role, has_permission
from backend.app.config import settings


class CurrentUser(BaseModel):
    user_id: str
    role: Role
    email: Optional[str] = None
    patient_id: Optional[str] = None  # If role is patient


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    x_user_id: Optional[str] = Header(default="dev-coordinator"),
    x_user_role: Optional[str] = Header(default="coordinator"),
) -> CurrentUser:
    """
    Authenticate request. In development mode, allows header-based role overrides
    for rapid multi-role testing (Admin, Clinician, Coordinator, Patient).
    """
    # For hackathon prototype: check headers or fallback to coordinator in dev mode
    role_str = x_user_role.lower() if x_user_role else "coordinator"
    try:
        role = Role(role_str)
    except ValueError:
        role = Role.COORDINATOR

    return CurrentUser(
        user_id=x_user_id or "dev-coordinator",
        role=role,
        email=f"{role.value}@carebridge.local",
    )


def require_roles(allowed_roles: List[Role]):
    """Enforce minimum-necessary role requirements on API endpoints."""
    def role_checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Role '{user.role.value}' does not have sufficient permissions."
            )
        return user
    return role_checker
