from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.provider import Provider
from backend.app.schemas.provider import ProviderCreate


class ProviderService:
    @staticmethod
    def get_provider_by_id(db: Session, provider_id: str) -> Optional[Provider]:
        return db.query(Provider).filter(Provider.id == provider_id).first()

    @staticmethod
    def list_providers(
        db: Session,
        specialty: Optional[str] = None,
        zip_code: Optional[str] = None,
        skip: int = 0,
        limit: int = 50
    ) -> List[Provider]:
        query = db.query(Provider)
        if specialty:
            query = query.filter(Provider.specialty.ilike(f"%{specialty}%"))
        if zip_code:
            query = query.filter(Provider.zip_code == zip_code)
        return query.offset(skip).limit(limit).all()

    @staticmethod
    def create_provider(db: Session, provider_in: ProviderCreate) -> Provider:
        db_provider = Provider(**provider_in.model_dump())
        db.add(db_provider)
        db.commit()
        db.refresh(db_provider)
        return db_provider
