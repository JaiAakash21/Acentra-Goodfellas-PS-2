from __future__ import annotations

import uuid
import hashlib
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

from app.errors import Conflict, Forbidden, NotFound, Unprocessable
from app.orchestration.transitions import PATIENT_VISIBLE
from app.schemas.case import Case, CaseCreate, ExtractRequest, CaseUpdate, CaseStatus
from app.services import authorization_service as authz
from app.services.audit_service import Actor, audit_op
from app.store import SERVER_TS, create_op, update_op
from app.utils.common import new_id
from backend.app.db.session import SessionLocal
from backend.app.models.case import Case as CaseRecord


# Member 1 functions
def create_case(store, user: dict, body: CaseCreate, case_id: str | None = None, document_id: str | None = None) -> dict:
    authz.require_roles(user, "COORDINATOR", "ADMIN")
    patient = store.get(f"users/{body.patient_id}")
    if patient is None or patient["role"] != "PATIENT":
        raise NotFound(f"Patient {body.patient_id} not found.")
    coordinator_id = user["user_id"] if user["role"] == "COORDINATOR" else (body.coordinator_id or user["user_id"])
    case_id, document_id = case_id or new_id("CASE"), document_id or new_id("DOC")

    case = Case(case_id=case_id, patient_id=body.patient_id, coordinator_id=coordinator_id, document_id=document_id,
                title=body.title, summary=body.summary, language=body.language).model_dump(mode="json")
    case.update(created_at=SERVER_TS, updated_at=SERVER_TS)
    checksum = body.checksum or (hashlib.sha256(body.document_text.encode()).hexdigest() if body.document_text else None)
    doc = {"document_id": document_id, "case_id": case_id, "filename": body.filename, "storage_uri": body.storage_uri,
           "checksum": checksum, "page_count": body.page_count, "uploaded_by": user["user_id"],
           "created_at": SERVER_TS}
    if body.document_text:
        doc["text"] = body.document_text  # synthetic text only; no API endpoint ever returns this field
    store.apply([
        create_op(f"cases/{case_id}", case),
        create_op(f"cases/{case_id}/documents/{document_id}", doc),
        update_op(f"users/{body.patient_id}", {"case_ids": [*patient.get("case_ids", []), case_id],
                                               "updated_at": SERVER_TS}),
        audit_op(Actor(user["user_id"], user["role"]), "CASE_CREATED", "CASE", case_id, case_id, None, "INGEST",
                 {"document_id": document_id}),
    ])
    return store.get(f"cases/{case_id}")


def list_cases(store, user: dict) -> list[dict]:
    role = user["role"]
    if role == "ADMIN":
        cases = store.list("cases")
    elif role == "PATIENT":
        cases = store.list("cases", {"patient_id": user["user_id"]})
    elif role == "COORDINATOR":
        cases = store.list("cases", {"coordinator_id": user["user_id"]})
    else:
        ids = {r["case_id"] for r in store.list("reviews")}
        cases = [c for c in (store.get(f"cases/{i}") for i in ids) if c]
    return sorted(cases, key=lambda c: c["case_id"])


def extract_case(store, user: dict, case_id: str, body: ExtractRequest) -> dict:
    authz.require_roles(user, "COORDINATOR", "ADMIN")
    case = authz.get_case_for(store, user, case_id)
    if case["workflow_state"] not in ("INGEST", "FAILED"):
        raise Conflict("This case has already been extracted.", code="ALREADY_EXTRACTED")
    from app.orchestration.graph import run_pipeline  # local import avoids a module cycle
    state = run_pipeline(store, case, Actor(user["user_id"], user["role"]), body.document_text, body.instructions)
    case = store.get(f"cases/{case_id}")
    return {"case": case, "paused_for_review": state.paused, "trace": state.trace,
            "untrusted_lines_ignored": len(state.flagged)}


PATIENT_HIDDEN_INSTRUCTION_FIELDS = {"confidence", "lint_status", "safety_status", "integrity_status",
                                     "reason_codes", "reasons", "task_recommendation", "extractor"}


def list_instructions(store, user: dict, case_id: str) -> list[dict]:
    authz.get_case_for(store, user, case_id)
    ins = sorted(store.list(f"cases/{case_id}/instructions"), key=lambda i: i["instruction_id"])
    if user["role"] != "PATIENT":
        return ins
    visible = {t["task_id"] for t in store.list("tasks", {"case_id": case_id}) if t["status"] in PATIENT_VISIBLE}
    return [{k: v for k, v in i.items() if k not in PATIENT_HIDDEN_INSTRUCTION_FIELDS}
            for i in ins if i.get("task_id") in visible]


def timeline(store, user: dict, case_id: str) -> list[dict]:
    from app.services.execution_service import list_events
    authz.get_case_for(store, user, case_id)
    events = list_events(store, case_id)
    if user["role"] == "PATIENT":
        visible = {t["task_id"] for t in store.list("tasks", {"case_id": case_id}) if t["status"] in PATIENT_VISIBLE}
        events = [{k: v for k, v in e.items() if k != "metadata"} | {"metadata": {"title": (e.get("metadata") or {}).get("title")}}
                  for e in events if e.get("task_id") in visible]
    return events


# Member 4 Class Service
class CaseService:
    @staticmethod
    def _to_dict(case: CaseRecord) -> Dict[str, Any]:
        return {
            "id": case.id,
            "patient_id": case.patient_id,
            "patient_name": case.patient_name,
            "hospital_name": case.hospital_name,
            "synthetic_mrn": case.synthetic_mrn,
            "primary_diagnosis": case.primary_diagnosis,
            "summary": case.summary,
            "summary_text": case.summary,
            "assigned_coordinator_id": case.assigned_coordinator_id,
            "discharge_date": case.discharge_date,
            "title": case.title,
            "status": case.status,
            "created_at": case.created_at,
            "updated_at": case.updated_at,
        }

    @staticmethod
    def create_case(case_in: CaseCreate) -> Dict[str, Any]:
        with SessionLocal() as db:
            now = datetime.now(timezone.utc)
            record = CaseRecord(
                id=str(uuid.uuid4()),
                patient_id=case_in.patient_id,
                patient_name=case_in.patient_name,
                hospital_name=case_in.hospital_name,
                synthetic_mrn=case_in.synthetic_mrn or "MRN-0000",
                primary_diagnosis=case_in.primary_diagnosis,
                summary=case_in.summary or case_in.document_text,
                assigned_coordinator_id=case_in.assigned_coordinator_id or case_in.coordinator_id,
                discharge_date=case_in.discharge_date,
                title=case_in.title,
                status=CaseStatus.PENDING.value,
                created_at=now,
                updated_at=now,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
            return CaseService._to_dict(record)

    @staticmethod
    def get_case_by_id(case_id: str) -> Optional[Dict[str, Any]]:
        with SessionLocal() as db:
            record = db.get(CaseRecord, case_id)
            return CaseService._to_dict(record) if record else None

    @staticmethod
    def list_cases(skip: int = 0, limit: int = 50, patient_id: Optional[str] = None) -> List[Dict[str, Any]]:
        with SessionLocal() as db:
            query = db.query(CaseRecord)
            if patient_id:
                query = query.filter(CaseRecord.patient_id == patient_id)
            records = query.order_by(CaseRecord.created_at.desc()).offset(skip).limit(limit).all()
            return [CaseService._to_dict(record) for record in records]

    @staticmethod
    def update_case(case_id: str, case_update: CaseUpdate) -> Optional[Dict[str, Any]]:
        with SessionLocal() as db:
            record = db.get(CaseRecord, case_id)
            if not record:
                return None
            for key, value in case_update.model_dump(exclude_unset=True).items():
                setattr(record, key, value.value if hasattr(value, "value") else value)
            db.commit()
            db.refresh(record)
            return CaseService._to_dict(record)
