#!/usr/bin/env python
"""Idempotent synthetic seed for CareBridge.

Running it twice produces the same rows, not duplicates: every insert is keyed
on a natural unique column and skipped when already present.

Everything created here is synthetic and labelled as such. The demo accounts
are refused outright when APP_ENV is not development, so this script cannot be
used to plant known credentials in a real deployment.

Usage:
    python scripts/seed_demo_data.py              # reference data + 3 cases
    python scripts/seed_demo_data.py --run-pipeline   # also run the pipeline
"""

from __future__ import annotations

import argparse
import sys
from datetime import date
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1] / "backend"
sys.path.insert(0, str(BACKEND))

from sqlalchemy import select  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.core.logging import configure_logging, get_logger  # noqa: E402
from app.db.session import session_scope, verify_mysql_connection  # noqa: E402
from app.models.clinical import DischargeCase, DischargeDocument  # noqa: E402
from app.models.directory import (  # noqa: E402
    Facility,
    Provider,
    ProviderLanguage,
    ProviderService,
)
from app.models.enums import CaseStatus, Language, UserRole  # noqa: E402
from app.models.identity import (  # noqa: E402
    Hospital,
    Patient,
    User,
    UserHospitalMembership,
)
from app.security.passwords import hash_password  # noqa: E402
from app.services import case_service  # noqa: E402

logger = get_logger("carebridge.seed")

FIXTURES = BACKEND / "tests" / "fixtures"

# Demo credentials. Development only — guarded below.
DEMO_PASSWORD = "CareBridge#2026"

HOSPITALS = [
    {
        "code": "MGH",
        "name": "Meridian General Hospital (synthetic)",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address_line": "12 Synthetic Avenue, Chennai",
        "phone": "+91-44-0000-0001",
    },
    {
        "code": "RCH",
        "name": "Riverside Community Hospital (synthetic)",
        "city": "Coimbatore",
        "state": "Tamil Nadu",
        "address_line": "4 Example Road, Coimbatore",
        "phone": "+91-422-0000-0002",
    },
]

FACILITIES = [
    {
        "code": "FAC-CHN-DIAG1",
        "name": "Chennai Central Diagnostics (synthetic)",
        "facility_type": "DIAGNOSTIC",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address_line": "88 Sample Street, Chennai",
        "phone": "+91-44-0000-1001",
        "opening_hours_text": "Mon-Sat 07:00-19:00",
    },
    {
        "code": "FAC-CHN-CARD1",
        "name": "Marina Heart Clinic (synthetic)",
        "facility_type": "CLINIC",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address_line": "21 Placeholder Lane, Chennai",
        "phone": "+91-44-0000-1002",
        "opening_hours_text": "Mon-Fri 09:00-17:00",
    },
    {
        "code": "FAC-CHN-ORTH1",
        "name": "Anna Nagar Bone & Joint Centre (synthetic)",
        "facility_type": "CLINIC",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address_line": "5 Illustrative Cross, Chennai",
        "phone": "+91-44-0000-1003",
        "opening_hours_text": "Mon-Sat 08:00-18:00",
    },
    {
        "code": "FAC-CBE-DIAG1",
        "name": "Coimbatore Metro Labs (synthetic)",
        "facility_type": "DIAGNOSTIC",
        "city": "Coimbatore",
        "state": "Tamil Nadu",
        "address_line": "9 Demo Nagar, Coimbatore",
        "phone": "+91-422-0000-1004",
        "opening_hours_text": "Mon-Sun 06:30-20:00",
    },
    {
        "code": "FAC-CHN-PHYS1",
        "name": "Adyar Physiotherapy Studio (synthetic)",
        "facility_type": "THERAPY",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "address_line": "33 Fictional Street, Chennai",
        "phone": "+91-44-0000-1005",
        "opening_hours_text": "Mon-Sat 07:00-20:00",
    },
]

PROVIDERS = [
    {
        "code": "PRV-CARD-001",
        "display_name": "Synthetic Cardiology Service A",
        "provider_type": "CLINICIAN",
        "specialty": "Cardiology",
        "qualification_text": "Synthetic record — not a real clinician",
        "facility_code": "FAC-CHN-CARD1",
        "phone": "+91-44-0000-2001",
        "services": [
            ("CARDIOLOGY", "Cardiology consultation", "CONSULT"),
            ("ECG", "Electrocardiogram (ECG)", "LAB"),
            ("ECHO", "Echocardiogram", "LAB"),
        ],
        "languages": ["en", "ta"],
    },
    {
        "code": "PRV-ORTH-001",
        "display_name": "Synthetic Orthopaedic Service B",
        "provider_type": "CLINICIAN",
        "specialty": "Orthopaedics",
        "qualification_text": "Synthetic record — not a real clinician",
        "facility_code": "FAC-CHN-ORTH1",
        "phone": "+91-44-0000-2002",
        "services": [
            ("ORTHOPAEDICS", "Orthopaedic consultation", "CONSULT"),
            ("XRAY", "X-ray imaging", "LAB"),
        ],
        "languages": ["en", "ta", "hi"],
    },
    {
        "code": "PRV-LAB-001",
        "display_name": "Chennai Central Diagnostics — Lab Services",
        "provider_type": "LAB",
        "specialty": "Pathology",
        "facility_code": "FAC-CHN-DIAG1",
        "phone": "+91-44-0000-2003",
        "services": [
            ("CBC", "Complete Blood Count (CBC)", "LAB"),
            ("LIPID", "Lipid profile", "LAB"),
            ("FBS", "Fasting blood glucose", "LAB"),
            ("HBA1C", "HbA1c", "LAB"),
            ("ECG", "Electrocardiogram (ECG)", "LAB"),
            ("RFT", "Renal function test", "LAB"),
            ("LFT", "Liver function test", "LAB"),
            ("URINE", "Urine routine examination", "LAB"),
        ],
        "languages": ["en", "ta"],
    },
    {
        "code": "PRV-LAB-002",
        "display_name": "Coimbatore Metro Labs — Diagnostics",
        "provider_type": "LAB",
        "specialty": "Pathology",
        "facility_code": "FAC-CBE-DIAG1",
        "phone": "+91-422-0000-2004",
        "services": [
            ("CBC", "Complete Blood Count (CBC)", "LAB"),
            ("LIPID", "Lipid profile", "LAB"),
            ("FBS", "Fasting blood glucose", "LAB"),
            ("HBA1C", "HbA1c", "LAB"),
        ],
        "languages": ["en", "ta", "hi"],
    },
    {
        "code": "PRV-PHYS-001",
        "display_name": "Adyar Physiotherapy Studio — Rehab Team",
        "provider_type": "THERAPY",
        "specialty": "Physiotherapy",
        "facility_code": "FAC-CHN-PHYS1",
        "phone": "+91-44-0000-2005",
        "services": [
            ("PHYSIOTHERAPY", "Physiotherapy and rehabilitation", "THERAPY"),
            ("WOUND_CARE", "Dressing and wound care", "THERAPY"),
        ],
        "languages": ["en", "ta"],
    },
    {
        "code": "PRV-GEN-001",
        "display_name": "Synthetic General Medicine Service C",
        "provider_type": "CLINICIAN",
        "specialty": "General Medicine",
        "facility_code": "FAC-CBE-DIAG1",
        "phone": "+91-422-0000-2006",
        "services": [
            ("GENERAL_MEDICINE", "General medicine consultation", "CONSULT"),
            ("HBA1C", "HbA1c", "LAB"),
        ],
        "languages": ["en", "ta", "hi"],
    },
]

PATIENTS = [
    {
        "synthetic_mrn": "SYN-CARD-0001",
        "full_name": "Anandhi Raman (synthetic)",
        "hospital_code": "MGH",
        "date_of_birth": date(1968, 3, 14),
        "sex": "Female",
        "preferred_language": "ta",
        "city": "Chennai",
        "email": "patient.anandhi@carebridge.local",
        "fixture": "cardiology_summary.txt",
        "diagnosis": "Acute coronary syndrome, managed medically. Hypertension.",
        "department": "Cardiology",
    },
    {
        "synthetic_mrn": "SYN-ORTH-0002",
        "full_name": "Karthik Subramanian (synthetic)",
        "hospital_code": "MGH",
        "date_of_birth": date(1985, 7, 2),
        "sex": "Male",
        "preferred_language": "en",
        "city": "Chennai",
        "email": "patient.karthik@carebridge.local",
        "fixture": "orthopedic_summary.txt",
        "diagnosis": "Right tibial shaft fracture, internal fixation performed.",
        "department": "Orthopaedics",
    },
    {
        "synthetic_mrn": "SYN-AMBG-0003",
        "full_name": "Meena Joseph (synthetic)",
        "hospital_code": "RCH",
        "date_of_birth": date(1960, 11, 20),
        "sex": "Female",
        "preferred_language": "hi",
        "city": "Coimbatore",
        "email": "patient.meena@carebridge.local",
        "fixture": "ambiguous_summary.txt",
        "diagnosis": "Type 2 diabetes mellitus with poor glycaemic control.",
        "department": "General Medicine",
    },
]

STAFF = [
    {
        "email": "authority@carebridge.local",
        "full_name": "Hospital Authority (demo)",
        "role": UserRole.HOSPITAL_AUTHORITY,
        "hospital_codes": ["MGH", "RCH"],
        "position_title": "Discharge Coordinator",
    },
    {
        "email": "authority.mgh@carebridge.local",
        "full_name": "MGH Authority (demo, scoped)",
        "role": UserRole.HOSPITAL_AUTHORITY,
        "hospital_codes": ["MGH"],
        "position_title": "Ward Coordinator",
    },
    {
        "email": "admin@carebridge.local",
        "full_name": "System Administrator (demo)",
        "role": UserRole.ADMIN,
        "hospital_codes": [],
        "position_title": None,
    },
]


class Counter:
    def __init__(self) -> None:
        self.created: dict[str, int] = {}
        self.existing: dict[str, int] = {}

    def add(self, label: str, was_created: bool) -> None:
        bucket = self.created if was_created else self.existing
        bucket[label] = bucket.get(label, 0) + 1

    def report(self) -> str:
        lines = ["", "Seed summary", "-" * 48]
        labels = sorted(set(self.created) | set(self.existing))
        for label in labels:
            lines.append(
                f"  {label:<26} created={self.created.get(label, 0):<4} "
                f"already present={self.existing.get(label, 0)}"
            )
        return "\n".join(lines)


def seed_hospitals(db: Session, counter: Counter) -> dict[str, Hospital]:
    out: dict[str, Hospital] = {}
    for spec in HOSPITALS:
        hospital = db.execute(
            select(Hospital).where(Hospital.code == spec["code"])
        ).scalar_one_or_none()
        if hospital is None:
            hospital = Hospital(**spec, is_synthetic=True, is_active=True)
            db.add(hospital)
            db.flush()
            counter.add("hospitals", True)
        else:
            counter.add("hospitals", False)
        out[spec["code"]] = hospital
    return out


def seed_facilities(db: Session, counter: Counter) -> dict[str, Facility]:
    out: dict[str, Facility] = {}
    for spec in FACILITIES:
        facility = db.execute(
            select(Facility).where(Facility.code == spec["code"])
        ).scalar_one_or_none()
        if facility is None:
            facility = Facility(**spec, is_synthetic=True, is_active=True)
            db.add(facility)
            db.flush()
            counter.add("facilities", True)
        else:
            counter.add("facilities", False)
        out[spec["code"]] = facility
    return out


def seed_providers(
    db: Session, facilities: dict[str, Facility], counter: Counter
) -> None:
    for spec in PROVIDERS:
        provider = db.execute(
            select(Provider).where(Provider.code == spec["code"])
        ).scalar_one_or_none()
        if provider is None:
            facility = facilities.get(spec["facility_code"])
            provider = Provider(
                code=spec["code"],
                display_name=spec["display_name"],
                provider_type=spec["provider_type"],
                specialty=spec.get("specialty"),
                qualification_text=spec.get("qualification_text"),
                facility_id=facility.id if facility else None,
                phone=spec.get("phone"),
                notes="Synthetic directory entry. Not a real provider.",
                is_synthetic=True,
                is_active=True,
            )
            db.add(provider)
            db.flush()
            counter.add("providers", True)
        else:
            counter.add("providers", False)

        for code, name, category in spec["services"]:
            existing = db.execute(
                select(ProviderService).where(
                    ProviderService.provider_id == provider.id,
                    ProviderService.service_code == code,
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    ProviderService(
                        provider_id=provider.id,
                        service_code=code,
                        service_name=name,
                        service_category=category,
                        is_active=True,
                    )
                )
                counter.add("provider services", True)
            else:
                counter.add("provider services", False)

        for lang in spec["languages"]:
            existing = db.execute(
                select(ProviderLanguage).where(
                    ProviderLanguage.provider_id == provider.id,
                    ProviderLanguage.language == Language(lang),
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(ProviderLanguage(provider_id=provider.id, language=Language(lang)))
                counter.add("provider languages", True)
            else:
                counter.add("provider languages", False)


def _upsert_user(
    db: Session,
    *,
    email: str,
    full_name: str,
    role: UserRole,
    language: str,
    counter: Counter,
) -> User:
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        user = User(
            email=email,
            password_hash=hash_password(DEMO_PASSWORD),
            full_name=full_name,
            role=role,
            preferred_language=language,
            is_active=True,
            is_demo_account=True,
        )
        db.add(user)
        db.flush()
        counter.add("users", True)
    else:
        counter.add("users", False)
    return user


def seed_staff(db: Session, hospitals: dict[str, Hospital], counter: Counter) -> None:
    for spec in STAFF:
        user = _upsert_user(
            db,
            email=spec["email"],
            full_name=spec["full_name"],
            role=spec["role"],
            language="en",
            counter=counter,
        )
        for code in spec["hospital_codes"]:
            hospital = hospitals[code]
            existing = db.execute(
                select(UserHospitalMembership).where(
                    UserHospitalMembership.user_id == user.id,
                    UserHospitalMembership.hospital_id == hospital.id,
                )
            ).scalar_one_or_none()
            if existing is None:
                db.add(
                    UserHospitalMembership(
                        user_id=user.id,
                        hospital_id=hospital.id,
                        position_title=spec["position_title"],
                        is_active=True,
                    )
                )
                counter.add("hospital memberships", True)
            else:
                counter.add("hospital memberships", False)


def seed_patients_and_cases(
    db: Session, hospitals: dict[str, Hospital], counter: Counter
) -> list[tuple[DischargeCase, DischargeDocument]]:
    results: list[tuple[DischargeCase, DischargeDocument]] = []

    for spec in PATIENTS:
        hospital = hospitals[spec["hospital_code"]]
        user = _upsert_user(
            db,
            email=spec["email"],
            full_name=spec["full_name"],
            role=UserRole.PATIENT,
            language=spec["preferred_language"],
            counter=counter,
        )

        patient = db.execute(
            select(Patient).where(Patient.synthetic_mrn == spec["synthetic_mrn"])
        ).scalar_one_or_none()
        if patient is None:
            patient = Patient(
                user_id=user.id,
                hospital_id=hospital.id,
                synthetic_mrn=spec["synthetic_mrn"],
                full_name=spec["full_name"],
                date_of_birth=spec["date_of_birth"],
                sex=spec["sex"],
                preferred_language=spec["preferred_language"],
                timezone="Asia/Kolkata",
                city=spec["city"],
                notes="Synthetic patient record created by the demo seed script.",
                is_synthetic=True,
            )
            db.add(patient)
            db.flush()
            counter.add("patients", True)
        else:
            counter.add("patients", False)

        # One case per patient, keyed on the patient so re-runs do not duplicate.
        case = db.execute(
            select(DischargeCase).where(DischargeCase.patient_id == patient.id)
        ).scalars().first()
        if case is None:
            case = DischargeCase(
                case_reference=case_service.generate_case_reference(db, hospital),
                patient_id=patient.id,
                hospital_id=hospital.id,
                created_by_user_id=None,
                status=CaseStatus.CREATED,
                primary_diagnosis_text=spec["diagnosis"],
                department=spec["department"],
                is_synthetic=True,
            )
            db.add(case)
            db.flush()
            counter.add("discharge cases", True)
        else:
            counter.add("discharge cases", False)

        fixture_path = FIXTURES / spec["fixture"]
        if not fixture_path.exists():
            raise FileNotFoundError(f"Missing fixture: {fixture_path}")
        raw = fixture_path.read_bytes()

        from app.agents.ingestion import ingest

        ingested = ingest(
            raw_bytes=raw,
            original_filename=spec["fixture"],
            declared_mime="text/plain",
        )
        document = db.execute(
            select(DischargeDocument).where(
                DischargeDocument.case_id == case.id,
                DischargeDocument.content_hash == ingested.content_hash,
            )
        ).scalar_one_or_none()
        if document is None:
            document = DischargeDocument(
                case_id=case.id,
                uploaded_by_user_id=None,
                original_filename=ingested.original_filename,
                stored_filename=ingested.stored_filename,
                mime_type=ingested.mime_type,
                size_bytes=ingested.size_bytes,
                content_hash=ingested.content_hash,
                page_count=ingested.page_count,
                extracted_text=ingested.text,
                section_map=ingested.section_map,
                text_extraction_method=ingested.extraction_method,
            )
            db.add(document)
            if case.status == CaseStatus.CREATED:
                case.status = CaseStatus.DOCUMENT_UPLOADED
            db.flush()
            counter.add("discharge documents", True)
        else:
            counter.add("discharge documents", False)

        results.append((case, document))

    return results


def run_pipelines(db: Session, pairs: list[tuple[DischargeCase, DischargeDocument]]) -> None:
    from app.services import pipeline_service

    for case, document in pairs:
        run = pipeline_service.execute_pipeline(
            db,
            case=case,
            document=document,
            actor_user_id=None,
            actor_role="SEED_SCRIPT",
        )
        logger.info(
            f"case {case.case_reference}: run {run.run_uid} -> {run.status.value} "
            f"(extracted {run.instructions_extracted}, safe {run.instructions_safe}, "
            f"flagged {run.instructions_flagged}, tasks {run.tasks_created})"
        )
        print(
            f"  {case.case_reference:<14} {run.status.value:<24} "
            f"extracted={run.instructions_extracted:<3} safe={run.instructions_safe:<3} "
            f"review={run.instructions_flagged:<3} tasks={run.tasks_created}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed synthetic CareBridge data.")
    parser.add_argument(
        "--run-pipeline",
        action="store_true",
        help="Also run the agent pipeline over each seeded case.",
    )
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    settings.validate_runtime()

    if not settings.is_development and not settings.is_test:
        print(
            "Refusing to seed demo accounts outside development. "
            f"APP_ENV is '{settings.app_env}'.",
            file=sys.stderr,
        )
        return 2
    if not settings.seed_demo_accounts:
        print("SEED_DEMO_ACCOUNTS is false; refusing to create demo credentials.", file=sys.stderr)
        return 2

    info = verify_mysql_connection()
    print(f"MySQL {info['server_version']} — database '{info['database']}'")

    counter = Counter()
    with session_scope() as db:
        hospitals = seed_hospitals(db, counter)
        facilities = seed_facilities(db, counter)
        seed_providers(db, facilities, counter)
        seed_staff(db, hospitals, counter)
        pairs = seed_patients_and_cases(db, hospitals, counter)
        case_ids = [(c.id, d.id) for c, d in pairs]

    print(counter.report())

    if args.run_pipeline:
        print("\nRunning the agent pipeline over each seeded case")
        print("-" * 48)
        with session_scope() as db:
            reloaded = [
                (db.get(DischargeCase, cid), db.get(DischargeDocument, did))
                for cid, did in case_ids
            ]
            run_pipelines(db, reloaded)

    print(
        "\nDemo accounts (development only, password shared by all):\n"
        f"  password: {DEMO_PASSWORD}\n"
        "  patient.anandhi@carebridge.local    PATIENT  (cardiology case, Tamil)\n"
        "  patient.karthik@carebridge.local    PATIENT  (orthopaedic case, English)\n"
        "  patient.meena@carebridge.local      PATIENT  (ambiguous case, Hindi)\n"
        "  authority@carebridge.local          HOSPITAL_AUTHORITY (MGH + RCH)\n"
        "  authority.mgh@carebridge.local      HOSPITAL_AUTHORITY (MGH only)\n"
        "  admin@carebridge.local              ADMIN\n"
        "\nAll records above are synthetic. Do not reuse these credentials anywhere real."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
