from typing import List, Optional
from sqlalchemy.orm import Session
from backend.app.models.case import Case
from backend.app.schemas.case import CaseCreate, CaseUpdate


class CaseService:
    @staticmethod
    def get_case_by_id(db: Session, case_id: str) -> Optional[Case]:
        return db.query(Case).filter(Case.id == case_id).first()

    @staticmethod
    def list_cases(db: Session, skip: int = 0, limit: int = 50) -> List[Case]:
        return db.query(Case).offset(skip).limit(limit).all()

    @staticmethod
    def create_case(db: Session, case_in: CaseCreate) -> Case:
        db_case = Case(
            patient_id=case_in.patient_id,
            synthetic_mrn=case_in.synthetic_mrn,
            primary_diagnosis=case_in.primary_diagnosis,
            summary=case_in.summary,
            assigned_coordinator_id=case_in.assigned_coordinator_id,
            discharge_date=case_in.discharge_date,
            status="pending",
        )
        db.add(db_case)
        db.commit()
        db.refresh(db_case)
        return db_case

    @staticmethod
    def update_case(db: Session, case_id: str, case_update: CaseUpdate) -> Optional[Case]:
        db_case = db.query(Case).filter(Case.id == case_id).first()
        if not db_case:
            return None
        update_data = case_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            if value is not None:
                setattr(db_case, key, value.value if hasattr(value, "value") else value)
        db.commit()
        db.refresh(db_case)
        return db_case
