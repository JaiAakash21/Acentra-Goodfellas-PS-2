from enum import Enum
from typing import Set, Union


class Role(str, Enum):
    PATIENT = "PATIENT"
    COORDINATOR = "COORDINATOR"
    REVIEWER = "REVIEWER"
    ADMIN = "ADMIN"

    @classmethod
    def from_str(cls, value: Union[str, "Role"]) -> "Role":
        if isinstance(value, Role):
            return value
        val_upper = str(value).strip().upper()
        # Backward compatibility for clinician -> reviewer
        if val_upper == "CLINICIAN":
            return cls.REVIEWER
        try:
            return cls(val_upper)
        except ValueError:
            return cls.COORDINATOR


# Minimum necessary access permissions
ROLE_PERMISSIONS = {
    Role.ADMIN: {
        "cases:read", "cases:write", "cases:delete",
        "tasks:read", "tasks:write",
        "reviews:read", "reviews:write", "reviews:resolve",
        "providers:read", "providers:write",
        "knowledge:read", "knowledge:write",
        "audit:read",
        "system:manage"
    },
    Role.REVIEWER: {
        "cases:read", "cases:write",
        "tasks:read", "tasks:write",
        "reviews:read", "reviews:write", "reviews:resolve",  # Clinical approval authority
        "providers:read",
        "knowledge:read",
        "audit:read"
    },
    Role.COORDINATOR: {
        "cases:read", "cases:write",
        "tasks:read", "tasks:write",
        "reviews:read", "reviews:write",
        "providers:read", "providers:write",
        "knowledge:read",
        "audit:read"
    },
    Role.PATIENT: {
        "cases:read_own",
        "tasks:read_own",
        "providers:read",
        "knowledge:read"
    }
}


def has_permission(user_role: Union[Role, str], required_permission: str) -> bool:
    """Check if a given role has the required permission under RBAC rules."""
    role = Role.from_str(user_role)
    permissions = ROLE_PERMISSIONS.get(role, set())
    return required_permission in permissions

