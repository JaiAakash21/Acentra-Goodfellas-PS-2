# Intelligence Architecture

This document describes the boundary and responsibilities for the Member 2 (Intelligence) components of the CareBridge system.

## 1. LLM Responsibility
The LLM serves exclusively as a **structured candidate extractor**. It is responsible for parsing deterministic `ExtractedPage` blocks and producing candidate `Instruction` objects in strict JSON. The LLM does NOT diagnose, treat, or directly dictate clinical outcomes. It merely acts as a text organization tool to map unformatted discharge paragraphs into structured data shapes.

## 2. Deterministic Validation Responsibility
Because the LLM is probabilistic and untrusted, the system relies on a **deterministic validation layer** (Care Plan Linter and Evidence Validator) that operates *after* Pydantic parsing. This layer verifies actionability, ensures dates are handled strictly (e.g. keeping relative dates relative), flags conflicts and missing information, and determines the final `actionability` status of any proposed instruction.

## 3. Evidence Contract
Every candidate instruction must prove its lineage. The LLM must supply an exact `source_page` and integer `source_span`. The deterministic validator then slices the exact bounds from the PyMuPDF `ExtractedPage` and strictly compares it against the LLM's `original_text` (ignoring harmless PDF whitespace). If they do not match exactly, the instruction is degraded to `NEEDS_REVIEW`. 

## 4. No-Invention Rule
The LLM is strictly prohibited from inferring missing facts. If a medication dosage is not present, it must remain `null`. If a date is written as "next week", it must be returned as `relative_text="next week"` rather than fabricating an exact 7-day threshold. Ambiguity strictly delegates to `NEEDS_REVIEW`.

## 5. Mock vs Real Provider
To maintain offline testing, the system isolates extraction behind a `BaseLLMExtractor` adapter. 
- By default, `CAREBRIDGE_LLM_MODE="MOCK"` is used, instantly executing a golden-path ruleset with zero external dependencies so `pytest` works offline.
- When configured via `CAREBRIDGE_LLM_MODE="REAL"` and `OPENAI_API_KEY="..."`, the pipeline switches to the true LLM provider (`RealLLMExtractor`). 

## 6. Failure Behavior
If the LLM returns malformed JSON, hallucinates unsupported JSON fields, or fails Pydantic schema validation, the system fails gracefully by injecting a fallback `Instruction` of type `UNKNOWN` with `actionability="NEEDS_REVIEW"`. Under no circumstances will bad output become a silently trusted autonomous instruction.

## 7. Member 1 Integration
Member 1 (Orchestration/Backend) should not invoke LangChain or LLMs itself. Instead, it purely calls the `analyze_document(pdf_bytes, case_id, document_id)` boundary. It receives a strongly typed `DocumentAnalysisResult` which contains all the `Instruction` objects and `LintResult` metadata needed for Firestore persistence, timeline building, and Member 4's safety routing.
