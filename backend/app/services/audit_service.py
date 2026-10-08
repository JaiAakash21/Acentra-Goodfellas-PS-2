from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.audit import AuditLog
from backend.app.schemas.audit import AuditLogCreate


class AuditService:
    @staticmethod
    def list_logs(
        db: Session,
        user_id: Optional[str] = None,
        resource_type: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ) -> List[AuditLog]:
        query = db.query(AuditLog)
        if user_id:
            query = query.filter(AuditLog.user_id == user_id)
        if resource_type:
            query = query.filter(AuditLog.resource_type == resource_type)
        return query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()

    @staticmethod
    def create_log(db: Session, log_in: AuditLogCreate) -> AuditLog:
        db_log = AuditLog(**log_in.model_dump())
        db.add(db_log)
        db.commit()
        db.refresh(db_log)
        return db_log
