from enum import Enum
from typing import List, Set


class Role(str, Enum):
    ADMIN = "admin"
    CLINICIAN = "clinician"
    COORDINATOR = "coordinator"
    PATIENT = "patient"


# Minimum necessary access permissions
ROLE_PERMISSIONS = {
    Role.ADMIN: {
        "cases:read", "cases:write", "cases:delete",
        "tasks:read", "tasks:write",
        "reviews:read", "reviews:write",
        "providers:read", "providers:write",
        "audit:read",
        "system:manage"
    },
    Role.CLINICIAN: {
        "cases:read", "cases:write",
        "tasks:read", "tasks:write",
        "reviews:read", "reviews:write",  # Clinical approval authority
        "providers:read",
        "audit:read"
    },
    Role.COORDINATOR: {
        "cases:read", "cases:write",
        "tasks:read", "tasks:write",
        "reviews:read",                   # Can view review status, submit for review
        "providers:read", "providers:write",
        "audit:read"
    },
    Role.PATIENT: {
        "cases:read_own",
        "tasks:read_own",
        "providers:read"
    }
}


def has_permission(user_role: Role, required_permission: str) -> bool:
    """Check if a given role has the required permission under RBAC rules."""
    permissions = ROLE_PERMISSIONS.get(user_role, set())
    return required_permission in permissions
