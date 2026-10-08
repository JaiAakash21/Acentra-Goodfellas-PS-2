from fastapi import APIRouter, Depends

from app.config import get_settings
from app.dependencies import get_current_user, get_store_dep
from app.errors import Conflict
from app.schemas.user import User, UserCreate
from app.services.authorization_service import require_roles
from app.store import SERVER_TS, create_op
from app.services.audit_service import Actor, audit_op
from app.utils.common import new_id, ok

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me")
def me(user=Depends(get_current_user)):
    return ok({k: v for k, v in user.items() if k != "firebase_uid"})


@router.get("")
def list_users(user=Depends(get_current_user), store=Depends(get_store_dep)):
    require_roles(user, "ADMIN")
    return ok(sorted(store.list("users"), key=lambda u: u["user_id"]))


@router.post("", status_code=201)
def create_user(body: UserCreate, user=Depends(get_current_user), store=Depends(get_store_dep)):
    require_roles(user, "ADMIN")
    uid = body.user_id or new_id("USR")
    if store.get(f"users/{uid}"):
        raise Conflict(f"User {uid} already exists.", code="ALREADY_EXISTS")
    doc = User(user_id=uid, **body.model_dump(exclude={"user_id"})).model_dump(mode="json")
    doc.update(created_at=SERVER_TS, updated_at=SERVER_TS)
    store.apply([create_op(f"users/{uid}", doc),
                 audit_op(Actor(user["user_id"], user["role"]), "USER_CREATED", "USER", uid, None,
                          metadata={"role": body.role.value})])
    if get_settings().auth_mode == "firebase" and body.firebase_uid:
        # Custom claims let the Next.js client's Firestore rules scope onSnapshot listeners.
        from firebase_admin import auth as fb_auth
        from app.firebase_config import init_firebase
        init_firebase()
        fb_auth.set_custom_user_claims(body.firebase_uid, {"user_id": uid, "role": body.role.value})
    return ok(store.get(f"users/{uid}"), "User created.")
