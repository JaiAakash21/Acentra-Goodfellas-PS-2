"""Test fixtures.

Tests run against a real MySQL database (`carebridge_test`), not SQLite. The
schema is created from the same models the application uses, so constraints
like the unique completion key are genuinely exercised.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

import pytest

BACKEND = Path(__file__).resolve().parents[1]
FIXTURES = BACKEND / "tests" / "fixtures"

# Point the app at the test database before any app module imports settings.
_base = os.getenv(
    "TEST_DATABASE_URL",
    "mysql+pymysql://carebridge_user:carebridge_dev_pw@127.0.0.1:3306/carebridge_test",
)
os.environ["DATABASE_URL"] = _base
os.environ["APP_ENV"] = "test"
os.environ["JWT_SECRET"] = "test-secret-key-that-is-long-enough-for-tests-abcdef"
os.environ["EXTRACTION_ENGINE"] = "heuristic"
os.environ["ALLOW_HEURISTIC_FALLBACK"] = "true"
os.environ["GEMINI_API_KEY"] = ""
os.environ["LOG_LEVEL"] = "WARNING"
os.environ["SEED_DEMO_ACCOUNTS"] = "true"

from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.core.config import get_settings  # noqa: E402
from app.db.session import get_engine, session_scope  # noqa: E402
from app.main import app as fastapi_app  # noqa: E402
from app.models import Base  # noqa: E402
from app.models.enums import CaseStatus, Language, UserRole  # noqa: E402
from app.models.clinical import DischargeCase, DischargeDocument  # noqa: E402
from app.models.directory import (  # noqa: E402
    Facility,
    Provider,
    ProviderLanguage,
    ProviderService,
)
from app.models.identity import (  # noqa: E402
    Hospital,
    Patient,
    User,
    UserHospitalMembership,
)
from app.security.passwords import hash_password  # noqa: E402
from app.security.rate_limit import limiter  # noqa: E402

TEST_PASSWORD = "TestPassw0rd!2026"


def _admin_url() -> str:
    """Same server, no database selected, so we can CREATE DATABASE."""
    return _base.rsplit("/", 1)[0] + "/"


@pytest.fixture(scope="session", autouse=True)
def _create_test_database():
    db_name = _base.rsplit("/", 1)[-1]
    admin_engine = create_engine(_admin_url(), future=True, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as conn:
        conn.execute(
            text(
                f"CREATE DATABASE IF NOT EXISTS `{db_name}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
        )
    admin_engine.dispose()

    engine = get_engine()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_tables():
    """Truncate between tests so each one starts from a known state."""
    limiter.reset()
    engine = get_engine()
    with engine.connect() as conn:
        conn.execute(text("SET FOREIGN_KEY_CHECKS=0"))
        for table in reversed(Base.metadata.sorted_tables):
            conn.execute(text(f"TRUNCATE TABLE `{table.name}`"))
        conn.execute(text("SET FOREIGN_KEY_CHECKS=1"))
        conn.commit()
    yield


@pytest.fixture
def client() -> TestClient:
    return TestClient(fastapi_app)


@pytest.fixture
def db() -> Session:
    with session_scope() as session:
        yield session


# --- Data builders ---------------------------------------------------------


def make_hospital(db: Session, code: str = "TST", name: str | None = None) -> Hospital:
    hospital = Hospital(
        code=code,
        name=name or f"Test Hospital {code}",
        city="Chennai",
        state="Tamil Nadu",
        is_synthetic=True,
        is_active=True,
    )
    db.add(hospital)
    db.flush()
    return hospital


def make_user(
    db: Session,
    *,
    email: str,
    role: UserRole,
    hospitals: list[Hospital] | None = None,
    password: str = TEST_PASSWORD,
    is_active: bool = True,
) -> User:
    user = User(
        email=email,
        password_hash=hash_password(password),
        full_name=f"Test {role.value}",
        role=role,
        is_active=is_active,
        is_demo_account=True,
        preferred_language="en",
    )
    db.add(user)
    db.flush()
    for hospital in hospitals or []:
        db.add(UserHospitalMembership(user_id=user.id, hospital_id=hospital.id))
    db.flush()
    return user


def make_patient(
    db: Session,
    *,
    hospital: Hospital,
    mrn: str,
    user: User | None = None,
    language: str = "en",
) -> Patient:
    patient = Patient(
        user_id=user.id if user else None,
        hospital_id=hospital.id,
        synthetic_mrn=mrn,
        full_name=f"Patient {mrn}",
        preferred_language=language,
        timezone="Asia/Kolkata",
        city="Chennai",
        is_synthetic=True,
    )
    db.add(patient)
    db.flush()
    return patient


def make_case(
    db: Session,
    *,
    patient: Patient,
    hospital: Hospital,
    reference: str | None = None,
    discharge_date: date | None = None,
) -> DischargeCase:
    case = DischargeCase(
        case_reference=reference or f"{hospital.code}-{patient.id:04d}",
        patient_id=patient.id,
        hospital_id=hospital.id,
        status=CaseStatus.CREATED,
        discharge_date=discharge_date,
        is_synthetic=True,
    )
    db.add(case)
    db.flush()
    return case


def attach_document(
    db: Session, *, case: DischargeCase, fixture: str = "cardiology_summary.txt"
) -> DischargeDocument:
    from app.agents.ingestion import ingest

    raw = (FIXTURES / fixture).read_bytes()
    ingested = ingest(raw_bytes=raw, original_filename=fixture, declared_mime="text/plain")
    document = DischargeDocument(
        case_id=case.id,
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
    case.status = CaseStatus.DOCUMENT_UPLOADED
    db.flush()
    return document


def make_provider(
    db: Session,
    *,
    code: str,
    name: str,
    specialty: str,
    services: list[tuple[str, str, str]],
    languages: list[str],
    city: str = "Chennai",
) -> Provider:
    facility = Facility(
        code=f"FAC-{code}",
        name=f"{name} Facility",
        facility_type="CLINIC",
        city=city,
        is_synthetic=True,
        is_active=True,
    )
    db.add(facility)
    db.flush()
    provider = Provider(
        code=code,
        display_name=name,
        provider_type="CLINICIAN",
        specialty=specialty,
        facility_id=facility.id,
        is_synthetic=True,
        is_active=True,
    )
    db.add(provider)
    db.flush()
    for service_code, service_name, category in services:
        db.add(
            ProviderService(
                provider_id=provider.id,
                service_code=service_code,
                service_name=service_name,
                service_category=category,
                is_active=True,
            )
        )
    for lang in languages:
        db.add(ProviderLanguage(provider_id=provider.id, language=Language(lang)))
    db.flush()
    return provider


def login(client: TestClient, email: str, password: str = TEST_PASSWORD) -> dict:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    return {
        "token": body["access_token"],
        "csrf": body["csrf_token"],
        "user": body["user"],
    }


def auth_headers(session: dict) -> dict[str, str]:
    """Bearer auth, which is CSRF-exempt by design."""
    return {"Authorization": f"Bearer {session['token']}"}


@pytest.fixture
def seeded(db: Session) -> dict:
    """A hospital, staff, admin, two patients with cases, and a provider."""
    hospital_a = make_hospital(db, code="HA", name="Hospital A")
    hospital_b = make_hospital(db, code="HB", name="Hospital B")

    staff_a = make_user(
        db, email="staff.a@test.local", role=UserRole.HOSPITAL_AUTHORITY, hospitals=[hospital_a]
    )
    staff_b = make_user(
        db, email="staff.b@test.local", role=UserRole.HOSPITAL_AUTHORITY, hospitals=[hospital_b]
    )
    admin = make_user(db, email="admin@test.local", role=UserRole.ADMIN)

    patient_user_1 = make_user(db, email="p1@test.local", role=UserRole.PATIENT)
    patient_user_2 = make_user(db, email="p2@test.local", role=UserRole.PATIENT)

    patient_1 = make_patient(db, hospital=hospital_a, mrn="SYN-T-0001", user=patient_user_1)
    patient_2 = make_patient(db, hospital=hospital_b, mrn="SYN-T-0002", user=patient_user_2)

    case_1 = make_case(db, patient=patient_1, hospital=hospital_a, reference="HA-0001")
    case_2 = make_case(db, patient=patient_2, hospital=hospital_b, reference="HB-0002")

    doc_1 = attach_document(db, case=case_1, fixture="cardiology_summary.txt")
    doc_2 = attach_document(db, case=case_2, fixture="ambiguous_summary.txt")

    provider = make_provider(
        db,
        code="PRV-T-CARD",
        name="Test Cardiology Service",
        specialty="Cardiology",
        services=[
            ("CARDIOLOGY", "Cardiology consultation", "CONSULT"),
            ("LIPID", "Lipid profile", "LAB"),
        ],
        languages=["en", "ta"],
    )

    db.commit()
    return {
        "hospital_a": hospital_a,
        "hospital_b": hospital_b,
        "staff_a": staff_a,
        "staff_b": staff_b,
        "admin": admin,
        "patient_user_1": patient_user_1,
        "patient_user_2": patient_user_2,
        "patient_1": patient_1,
        "patient_2": patient_2,
        "case_1": case_1,
        "case_2": case_2,
        "doc_1": doc_1,
        "doc_2": doc_2,
        "provider": provider,
    }
