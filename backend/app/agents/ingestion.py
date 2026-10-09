"""Document ingestion: validate, store, extract text, hash, map sections.

Uploaded content is untrusted. It is stored verbatim, never executed, never
interpolated into a prompt outside the fenced document block, and the filename
is discarded in favour of a generated storage name.
"""

from __future__ import annotations

import hashlib
import re
import secrets
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.errors import ValidationFailedError
from app.core.logging import get_logger

logger = get_logger("carebridge.ingestion")

ALLOWED_EXTENSIONS = {".txt", ".pdf"}
ALLOWED_MIME_TYPES = {
    "text/plain",
    "application/pdf",
    "application/octet-stream",  # browsers sometimes send this for .txt
}
PDF_MAGIC = b"%PDF-"


@dataclass
class IngestedDocument:
    stored_filename: str
    original_filename: str
    mime_type: str
    size_bytes: int
    content_hash: str
    text: str
    page_count: int | None
    section_map: list[dict]
    extraction_method: str


def _safe_original_name(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", (name or "upload").strip())[:255]
    return cleaned or "upload"


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _normalise_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = text.replace("\x00", "")
    # Collapse runs of blank lines but keep line structure for section mapping.
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def _extract_pdf_text(data: bytes, tmp_path: Path) -> tuple[str, int]:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise ValidationFailedError(f"PDF support is unavailable: {exc}")

    try:
        reader = PdfReader(str(tmp_path))
    except Exception:
        raise ValidationFailedError(
            "The PDF could not be opened. It may be corrupt or password protected."
        )

    if getattr(reader, "is_encrypted", False):
        raise ValidationFailedError(
            "The PDF is password protected. Please upload an unprotected copy."
        )

    pages: list[str] = []
    for page in reader.pages[:200]:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")

    # Page markers survive into the section map so citations can carry a page.
    joined = "\n".join(f"<<<PAGE {i + 1}>>>\n{t}" for i, t in enumerate(pages))
    return joined, len(reader.pages)


HEADING_RE = re.compile(r"^\s*([A-Z][A-Z0-9 /&'()-]{2,60})\s*:?\s*$")
LABEL_HEADING_RE = re.compile(
    r"^\s*((?:discharge|follow[-\s]?up|medication|investigation|warning|wound|diet|"
    r"activity|physiotherapy|rehabilitation|referral|instruction|advice|emergency|"
    r"test|lab)[A-Za-z /&'()-]{0,40})\s*:\s*$",
    re.IGNORECASE,
)


def build_section_map(text: str) -> tuple[str, list[dict]]:
    """Strip page markers and record (page, section, char range) spans."""
    sections: list[dict] = []
    out_lines: list[str] = []
    offset = 0
    page = 1 if "<<<PAGE 1>>>" in text else None
    current = {"page": page, "section": None, "start": 0}

    for raw in text.split("\n"):
        page_marker = re.fullmatch(r"<<<PAGE (\d+)>>>", raw.strip())
        if page_marker:
            page = int(page_marker.group(1))
            current["page"] = page
            continue

        stripped = raw.strip()
        is_heading = bool(
            stripped and (HEADING_RE.fullmatch(stripped) or LABEL_HEADING_RE.fullmatch(stripped))
        )
        if is_heading:
            if offset > current["start"]:
                sections.append({**current, "end": offset})
            current = {
                "page": page,
                "section": stripped.rstrip(":").strip(),
                "start": offset,
            }

        out_lines.append(raw)
        offset += len(raw) + 1

    sections.append({**current, "end": max(offset - 1, current["start"])})
    cleaned = "\n".join(out_lines)
    return cleaned, [s for s in sections if s["end"] > s["start"]]


def section_for_offset(section_map: list[dict], offset: int) -> dict | None:
    for span in section_map:
        if span["start"] <= offset < span["end"]:
            return span
    return None


def ingest(
    *, raw_bytes: bytes, original_filename: str, declared_mime: str | None
) -> IngestedDocument:
    """Validate and store an uploaded discharge summary."""
    settings = get_settings()

    if not raw_bytes:
        raise ValidationFailedError("The uploaded file is empty.")
    if len(raw_bytes) > settings.upload_max_bytes:
        raise ValidationFailedError(
            f"File exceeds the {settings.upload_max_mb} MB limit."
        )

    safe_name = _safe_original_name(original_filename)
    suffix = Path(safe_name).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise ValidationFailedError(
            "Only .txt and .pdf discharge summaries are accepted.",
            details={"allowed": sorted(ALLOWED_EXTENSIONS)},
        )

    mime = (declared_mime or "").split(";")[0].strip().lower() or "application/octet-stream"
    if mime not in ALLOWED_MIME_TYPES:
        raise ValidationFailedError(
            "Unsupported content type for a discharge summary.",
            details={"received": mime, "allowed": sorted(ALLOWED_MIME_TYPES)},
        )

    looks_like_pdf = raw_bytes[:5] == PDF_MAGIC
    if suffix == ".pdf" and not looks_like_pdf:
        raise ValidationFailedError("File has a .pdf extension but is not a PDF.")
    if suffix == ".txt" and looks_like_pdf:
        raise ValidationFailedError("File has a .txt extension but contains PDF data.")

    content_hash = _sha256(raw_bytes)
    stored_filename = f"{content_hash[:16]}_{secrets.token_hex(6)}{suffix}"
    target = settings.storage_path / stored_filename
    target.write_bytes(raw_bytes)
    try:
        target.chmod(0o600)
    except OSError:
        pass

    page_count: int | None = None
    if suffix == ".pdf":
        text, page_count = _extract_pdf_text(raw_bytes, target)
        method = "pypdf"
    else:
        try:
            text = raw_bytes.decode("utf-8")
        except UnicodeDecodeError:
            try:
                text = raw_bytes.decode("utf-16")
            except UnicodeDecodeError:
                text = raw_bytes.decode("latin-1", errors="replace")
        method = "plain"

    text = _normalise_text(text)
    if len(text.strip()) < 40:
        target.unlink(missing_ok=True)
        raise ValidationFailedError(
            "No readable text could be extracted from this file. If it is a "
            "scanned document, OCR it first and upload the text version."
        )

    cleaned_text, section_map = build_section_map(text)

    logger.info(
        "document ingested",
        extra={"event": "ingest", "status": "ok"},
    )
    return IngestedDocument(
        stored_filename=stored_filename,
        original_filename=safe_name,
        mime_type="application/pdf" if suffix == ".pdf" else "text/plain",
        size_bytes=len(raw_bytes),
        content_hash=content_hash,
        text=cleaned_text,
        page_count=page_count,
        section_map=section_map,
        extraction_method=method,
    )
