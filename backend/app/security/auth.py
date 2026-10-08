from typing import Optional, List, Union
from pydantic import BaseModel
from fastapi import Depends, HTTPException, Header, status
from backend.app.security.rbac import Role, has_permission
from backend.app.config import settings


class CurrentUser(BaseModel):
    user_id: str
    role: Role
    email: Optional[str] = None
    patient_id: Optional[str] = None  # Populated if role is PATIENT


def get_current_user(
    authorization: Optional[str] = Header(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_role: Optional[str] = Header(default=None),
    x_patient_id: Optional[str] = Header(default=None),
) -> CurrentUser:
    """
    Authenticate request via Firebase ID Token or developer header override.
    Verifies Firebase token and extracts custom claims ('role', 'patient_id').
    """
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split("Bearer ")[1].strip()

    if token:
        if token.startswith("mock:"):
            parts = token.split(":")
            role_str = parts[1] if len(parts) > 1 else "COORDINATOR"
            user_id = parts[2] if len(parts) > 2 else (x_user_id or "dev-user")
            role = Role.from_str(role_str or x_user_role or "COORDINATOR")
            patient_id = x_patient_id or (user_id if role == Role.PATIENT else None)
            return CurrentUser(
                user_id=user_id,
                role=role,
                email=f"{role.value.lower()}@carebridge.local",
                patient_id=patient_id,
            )
        if settings.auth_mode != "firebase":
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Firebase authentication is disabled")
        try:
            from backend.app.integrations.firebase import verify_firebase_id_token
            claims = verify_firebase_id_token(token)
            uid = claims.get("uid") or claims.get("user_id") or "unknown"
            role_claim = claims.get("role") or claims.get("roles", ["COORDINATOR"])[0] if isinstance(claims.get("roles"), list) else claims.get("role", "COORDINATOR")
            role = Role.from_str(role_claim)
            patient_id = claims.get("patient_id")
            email = claims.get("email")
            return CurrentUser(
                user_id=uid,
                role=role,
                email=email,
                patient_id=patient_id,
            )
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid or expired Firebase ID token: {str(e)}",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # In local development mode, allow header overrides for testing
    if not settings.FIREBASE_ENABLED or settings.DEBUG:
        role = Role.from_str(x_user_role or "COORDINATOR")
        user_id = x_user_id or "dev-coordinator"
        patient_id = x_patient_id or ("PT-SYNTH-1001" if role == Role.PATIENT else None)
        return CurrentUser(
            user_id=user_id,
            role=role,
            email=f"{role.value.lower()}@carebridge.local",
            patient_id=patient_id,
        )

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Missing Authorization header with Firebase ID token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def require_roles(allowed_roles: List[Role]):
    """Enforce minimum-necessary role requirements on API endpoints."""
    def role_checker(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        if user.role not in allowed_roles and user.role != Role.ADMIN:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Role '{user.role.value}' does not have sufficient permissions."
            )
        return user
    return role_checker
