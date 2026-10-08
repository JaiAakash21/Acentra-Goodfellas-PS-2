from typing import List, Optional, Tuple, Any
from pydantic import BaseModel, Field
from enum import Enum

class InstructionType(str, Enum):
    APPOINTMENT = "APPOINTMENT"
    TEST = "TEST"
    REFERRAL = "REFERRAL"
    MEDICATION = "MEDICATION"
    WARNING = "WARNING"
    INSTRUCTION = "INSTRUCTION"
    UNKNOWN = "UNKNOWN"

class Instruction(BaseModel):
    id: str
    case_id: str
    type: InstructionType
    title: str
    original_text: str
    patient_text: Optional[str] = None
    date: Optional[str] = None
    relative_days: Optional[int] = None
    relative_text: Optional[str] = None
    source_page: Optional[int] = None
    source_span: Optional[Tuple[int, int]] = None
    confidence: float = 1.0
    actionability: Optional[str] = None
    clinical_sensitivity: Optional[str] = None
    safety_status: Optional[str] = "PENDING"
    review_reason: Optional[str] = None

class LintResult(BaseModel):
    instruction_id: str
    evidence_valid: bool
    completeness: str
    actionability: str
    date_integrity: str
    conflict_status: str
    duplicate_status: str
    instruction_integrity: str
    clinical_sensitivity: str
    requires_review: bool
    reasons: List[str]

class DocumentSummary(BaseModel):
    total: int
    actionable: int
    needs_review: int

class DocumentAnalysisResult(BaseModel):
    document_id: str
    instructions: List[Instruction]
    lint_results: List[LintResult]
    extraction_errors: List[str] = []
    overall_status: str
    summary: DocumentSummary

class ExtractedBlock(BaseModel):
    page_number: int
    block_index: int
    text: str
    char_start: int
    char_end: int

class ExtractedPage(BaseModel):
    page_number: int
    text: str
    blocks: List[ExtractedBlock] = []
