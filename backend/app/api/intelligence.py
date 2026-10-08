from typing import List, Optional
from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException
from pydantic import BaseModel

from backend.app.security.auth import get_current_user, CurrentUser, require_roles
from backend.app.security.rbac import Role
from backend.app.schemas.common import APIResponse

from carebridge.intelligence.models import (
    Instruction,
    DocumentAnalysisResult,
    LintResult,
)
from carebridge.intelligence.service import analyze_document
from carebridge.intelligence.extraction import extract_text_from_pdf
from carebridge.intelligence.ai_extractor import extract_instructions_with_ai
from carebridge.intelligence.linter import lint_instructions

router = APIRouter(prefix="/intelligence", tags=["Intelligence"])


class AnalyzeTextRequest(BaseModel):
    case_id: str
    document_id: str = "DOC-001"
    text: str


class LintRequest(BaseModel):
    instructions: List[Instruction]


@router.post("/analyze-file", response_model=APIResponse)
async def analyze_document_file(
    case_id: str = Form(...),
    document_id: str = Form("DOC-001"),
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(require_roles([Role.COORDINATOR, Role.REVIEWER, Role.ADMIN])),
):
    """
    Ingest and analyze a discharge summary PDF using Member 2's AI Intelligence pipeline.
    Performs PDF extraction, structured AI instruction parsing, and clinical safety linting.
    """
    try:
        content = await file.read()
        result = analyze_document(content, case_id=case_id, document_id=document_id)
        return APIResponse(
            success=True,
            data=result.model_dump(),
            message="Document analysis completed successfully.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"AI Document analysis failed: {str(e)}")


@router.post("/analyze-text", response_model=APIResponse)
<<<<<<< HEAD
=======
@router.post("/analyze", response_model=APIResponse)
>>>>>>> a4fdbadd73005ca757365670788ead9d06aa3b65
async def analyze_document_text(
    payload: AnalyzeTextRequest,
    current_user: CurrentUser = Depends(require_roles([Role.COORDINATOR, Role.REVIEWER, Role.ADMIN])),
):
    """
    Analyze plain-text discharge summary instructions using Member 2's AI extraction and linter.
    """
    try:
        from backend.app.integrations.firestore import firestore_client
        if payload.text:
            firestore_client.save_patient_summary(payload.text)

        from carebridge.intelligence.models import ExtractedPage
        pages = [ExtractedPage(page_number=1, text=payload.text)]
        instructions = extract_instructions_with_ai(pages, payload.case_id)
        lint_results = lint_instructions(instructions)

        needs_review = sum(1 for res in lint_results if res.requires_review)
        actionable = sum(1 for res in lint_results if res.actionability == "ACTIONABLE" and not res.requires_review)
        overall_status = "REVIEW_REQUIRED" if needs_review > 0 else "VALID"

        summary = {
            "total": len(instructions),
            "actionable": actionable,
            "needs_review": needs_review,
        }

        return APIResponse(
            success=True,
            data={
                "document_id": payload.document_id,
                "instructions": [i.model_dump() for i in instructions],
                "lint_results": [l.model_dump() for l in lint_results],
                "overall_status": overall_status,
                "summary": summary,
            },
            message="Text extraction and linting completed.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Text analysis failed: {str(e)}")


@router.post("/lint", response_model=APIResponse)
async def lint_extracted_instructions(
    payload: LintRequest,
    current_user: CurrentUser = Depends(require_roles([Role.COORDINATOR, Role.REVIEWER, Role.ADMIN])),
):
    """
    Run Member 2 clinical safety linter across a set of instructions.
    Checks: evidence citation, date integrity, clinical sensitivity, conflicts, duplicates.
    """
    try:
        results = lint_instructions(payload.instructions)
        return APIResponse(
            success=True,
            data=[r.model_dump() for r in results],
            message="Instruction safety linting complete.",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Linting failed: {str(e)}")
