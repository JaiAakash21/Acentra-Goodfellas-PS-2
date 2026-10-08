from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from backend.app.schemas.knowledge import KnowledgeCreate, KnowledgeRead, KnowledgeUpdate
from backend.app.services.knowledge_service import KnowledgeService
from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.security.audit_context import record_audit_event

router = APIRouter(prefix="/knowledge", tags=["Knowledge / Wiki"])


@router.get("", response_model=List[KnowledgeRead], summary="List clinical and care wiki knowledge nodes")
def list_knowledge(
    category: Optional[str] = None,
    current_user: CurrentUser = Depends(get_current_user),
):
    return KnowledgeService.list_knowledge(category=category)


@router.get("/{knowledge_id}", response_model=KnowledgeRead, summary="Get knowledge document by ID")
def get_knowledge(
    knowledge_id: str,
    current_user: CurrentUser = Depends(get_current_user),
):
    item = KnowledgeService.get_knowledge_by_id(knowledge_id)
    if not item:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    return item


@router.post("", response_model=KnowledgeRead, status_code=status.HTTP_201_CREATED, summary="Create a knowledge item with document references")
def create_knowledge(
    item_in: KnowledgeCreate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    created = KnowledgeService.create_knowledge_item(item_in)
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="knowledge:create",
        entity="knowledge",
        entity_id=created["id"],
        metadata={"category": created["category"], "title": created["title"]},
    )
    return created


@router.patch("/{knowledge_id}", response_model=KnowledgeRead, summary="Update knowledge node linkages")
def update_knowledge(
    knowledge_id: str,
    update_in: KnowledgeUpdate,
    current_user: CurrentUser = Depends(require_roles([Role.ADMIN, Role.COORDINATOR, Role.REVIEWER])),
):
    updated = KnowledgeService.update_knowledge_item(knowledge_id, update_in)
    if not updated:
        raise HTTPException(status_code=404, detail="Knowledge item not found")
    record_audit_event(
        actor=current_user.user_id,
        role=current_user.role.value,
        event="knowledge:update",
        entity="knowledge",
        entity_id=knowledge_id,
    )
    return updated
