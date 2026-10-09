"""Provider matching (DB-only) and document ingestion validation."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.agents.ingestion import ingest
from app.agents.provider_match import match_providers, resolve_service_codes
from app.core.errors import ValidationFailedError
from tests.conftest import auth_headers, login, make_provider


# --- Provider matching -----------------------------------------------------


def test_service_text_maps_to_known_codes():
    assert "LIPID" in resolve_service_codes("Lipid profile after 4 weeks")
    assert "FBS" in resolve_service_codes("Fasting blood glucose")
    assert "ECG" in resolve_service_codes("ECG before the review")
    assert "CARDIOLOGY" in resolve_service_codes("Review in cardiology OPD")


def test_unknown_service_text_matches_nothing():
    assert resolve_service_codes("some unrecognised procedure") == []
    assert resolve_service_codes(None) == []


def test_match_returns_only_providers_that_exist_in_the_database(db, seeded):
    result = match_providers(db, service_text="Lipid profile")
    assert result.candidates
    for candidate in result.candidates:
        assert candidate.provider_id == seeded["provider"].id
        assert candidate.provider_name == "Test Cardiology Service"
        assert candidate.is_synthetic is True


def test_match_invents_nothing_when_no_provider_offers_the_service(db, seeded):
    """An unmatched need returns empty with an explanation, never a made-up name."""
    result = match_providers(db, service_text="MRI brain with contrast")
    assert result.candidates == []
    assert result.note is not None
    assert "nothing was guessed" in result.note.lower() or "invented" in result.note.lower()


def test_match_respects_city_filter(db, seeded):
    make_provider(
        db,
        code="PRV-T-CBE",
        name="Coimbatore Lab",
        specialty="Pathology",
        services=[("LIPID", "Lipid profile", "LAB")],
        languages=["en"],
        city="Coimbatore",
    )
    db.commit()

    chennai = match_providers(db, service_text="Lipid profile", city="Chennai")
    assert all(c.facility_city == "Chennai" for c in chennai.candidates)

    coimbatore = match_providers(db, service_text="Lipid profile", city="Coimbatore")
    assert all(c.facility_city == "Coimbatore" for c in coimbatore.candidates)


def test_match_explains_why_each_candidate_appeared(db, seeded):
    result = match_providers(
        db, service_text="Lipid profile", city="Chennai", language="ta"
    )
    assert result.candidates
    for candidate in result.candidates:
        assert candidate.match_reasons
        assert candidate.matched_service_code == "LIPID"


def test_match_notes_when_a_language_is_not_recorded(db, seeded):
    result = match_providers(db, service_text="Lipid profile", language="hi")
    assert result.candidates
    reasons = " ".join(result.candidates[0].match_reasons).lower()
    assert "no record of hi" in reasons


def test_inactive_provider_is_never_matched(db, seeded):
    seeded["provider"].is_active = False
    db.commit()
    result = match_providers(db, service_text="Lipid profile")
    assert result.candidates == []


def test_match_endpoint_carries_the_disclaimer(client: TestClient, seeded):
    session = login(client, "p1@test.local")
    response = client.get(
        "/api/v1/providers/match?service_text=Lipid%20profile",
        headers=auth_headers(session),
    )
    assert response.status_code == 200
    body = response.json()
    assert "not an appointment booking" in body["disclaimer"].lower()
    assert "synthetic" in body["disclaimer"].lower()


def test_match_endpoint_requires_authentication(client: TestClient, seeded):
    assert client.get("/api/v1/providers/match?service_text=CBC").status_code == 401


# --- Ingestion validation --------------------------------------------------


def test_plain_text_summary_is_ingested():
    content = (
        "DISCHARGE MEDICATIONS\n- Tab. Aspirin 75 mg once daily for 30 days\n"
        "FOLLOW-UP\n- Review in cardiology OPD after 2 weeks\n"
    ).encode()
    result = ingest(
        raw_bytes=content, original_filename="summary.txt", declared_mime="text/plain"
    )
    assert "Aspirin" in result.text
    assert result.content_hash
    assert result.section_map


def test_empty_file_is_rejected():
    with pytest.raises(ValidationFailedError):
        ingest(raw_bytes=b"", original_filename="x.txt", declared_mime="text/plain")


def test_unsupported_extension_is_rejected():
    with pytest.raises(ValidationFailedError) as exc:
        ingest(
            raw_bytes=b"a" * 100,
            original_filename="notes.docx",
            declared_mime="text/plain",
        )
    assert "txt" in str(exc.value).lower()


def test_extension_and_content_mismatch_is_rejected():
    with pytest.raises(ValidationFailedError):
        ingest(
            raw_bytes=b"%PDF-1.4 fake pdf content here padded out to be long enough",
            original_filename="summary.txt",
            declared_mime="text/plain",
        )


def test_file_with_no_readable_text_is_rejected():
    with pytest.raises(ValidationFailedError) as exc:
        ingest(raw_bytes=b"short", original_filename="x.txt", declared_mime="text/plain")
    assert "empty" in str(exc.value).lower() or "readable" in str(exc.value).lower()


def test_oversized_file_is_rejected():
    from app.core.config import get_settings

    oversized = b"x" * (get_settings().upload_max_bytes + 1024)
    with pytest.raises(ValidationFailedError) as exc:
        ingest(
            raw_bytes=oversized, original_filename="big.txt", declared_mime="text/plain"
        )
    assert "limit" in str(exc.value).lower()


def test_identical_uploads_produce_the_same_hash():
    content = b"DISCHARGE MEDICATIONS\n- Tab. Aspirin 75 mg once daily for 30 days\n"
    a = ingest(raw_bytes=content, original_filename="a.txt", declared_mime="text/plain")
    b = ingest(raw_bytes=content, original_filename="b.txt", declared_mime="text/plain")
    assert a.content_hash == b.content_hash


def test_duplicate_upload_to_a_case_is_not_stored_twice(client: TestClient, db, seeded):
    session = login(client, "staff.a@test.local")
    payload = (
        b"DISCHARGE MEDICATIONS\n- Tab. Aspirin 75 mg once daily for 30 days\n"
        b"FOLLOW-UP\n- Review in cardiology OPD after 2 weeks\n"
    )
    url = f"/api/v1/cases/{seeded['case_1'].id}/documents"

    first = client.post(
        url,
        headers=auth_headers(session),
        files={"file": ("summary.txt", payload, "text/plain")},
    )
    second = client.post(
        url,
        headers=auth_headers(session),
        files={"file": ("summary.txt", payload, "text/plain")},
    )
    assert first.status_code == 201
    assert second.status_code == 201
    assert first.json()["id"] == second.json()["id"]


def test_section_map_records_headings():
    content = (
        "DISCHARGE MEDICATIONS\n"
        "- Tab. Aspirin 75 mg once daily for 30 days\n"
        "FOLLOW-UP\n"
        "- Review in cardiology OPD after 2 weeks\n"
    ).encode()
    result = ingest(
        raw_bytes=content, original_filename="s.txt", declared_mime="text/plain"
    )
    sections = {s.get("section") for s in result.section_map}
    assert "DISCHARGE MEDICATIONS" in sections
    assert "FOLLOW-UP" in sections
