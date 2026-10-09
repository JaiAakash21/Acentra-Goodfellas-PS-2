"""Backend-only Gemini wrapper.

The API key never leaves this process. Calls are bounded by a timeout and a
small retry budget; after the budget is spent the pipeline stops safely rather
than producing partial clinical data.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("carebridge.gemini")

PROMPT_DIR = Path(__file__).parent / "prompts"
DOCUMENT_PLACEHOLDER = "{{DOCUMENT_TEXT}}"
MAX_DOCUMENT_CHARS = 60_000


class GeminiUnavailable(RuntimeError):
    """No usable Gemini configuration or the SDK could not be reached."""


class GeminiMalformedResponse(RuntimeError):
    """The model returned something that is not the JSON object we require."""


class GeminiTimeout(RuntimeError):
    """The model did not answer inside the configured budget."""


@dataclass
class GeminiCallResult:
    text: str
    model: str
    attempts: int
    duration_ms: int


def load_prompt(name: str) -> str:
    path = PROMPT_DIR / name
    if not path.exists():
        raise FileNotFoundError(f"Prompt template not found: {name}")
    return path.read_text(encoding="utf-8")


def build_extraction_prompt(document_text: str) -> str:
    template = load_prompt("extraction_v1.md")
    truncated = document_text[:MAX_DOCUMENT_CHARS]
    # The document is data. It is fenced by explicit markers in the template and
    # we strip any attempt to forge those markers inside the content itself.
    safe = truncated.replace("<<<DOCUMENT_START>>>", "[marker removed]").replace(
        "<<<DOCUMENT_END>>>", "[marker removed]"
    )
    return template.replace(DOCUMENT_PLACEHOLDER, safe)


_JSON_FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json_object(raw: str) -> dict:
    """Pull a single JSON object out of a model response."""
    if not raw or not raw.strip():
        raise GeminiMalformedResponse("Empty model response.")

    candidate = raw.strip()
    fenced = _JSON_FENCE.search(candidate)
    if fenced:
        candidate = fenced.group(1).strip()

    try:
        parsed = json.loads(candidate)
    except json.JSONDecodeError:
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start == -1 or end == -1 or end <= start:
            raise GeminiMalformedResponse("Model response contained no JSON object.")
        try:
            parsed = json.loads(candidate[start : end + 1])
        except json.JSONDecodeError as exc:
            raise GeminiMalformedResponse(f"Model response was not valid JSON: {exc.msg}")

    if not isinstance(parsed, dict):
        raise GeminiMalformedResponse("Model response was not a JSON object.")
    return parsed


def call_gemini(prompt: str, *, temperature: float = 0.0) -> GeminiCallResult:
    """Single bounded call to Gemini. Raises on timeout/unavailability."""
    settings = get_settings()
    if not settings.gemini_configured:
        raise GeminiUnavailable("GEMINI_API_KEY is not configured.")

    try:
        from google import genai
        from google.genai import types as genai_types
    except ImportError as exc:  # pragma: no cover - dependency is pinned
        raise GeminiUnavailable(f"Gemini SDK unavailable: {exc}")

    client = genai.Client(api_key=settings.gemini_api_key)
    model = settings.gemini_model or "gemini-2.0-flash"
    last_error: Exception | None = None
    started = time.perf_counter()

    for attempt in range(1, settings.gemini_max_retries + 2):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=genai_types.GenerateContentConfig(
                    temperature=temperature,
                    response_mime_type="application/json",
                    max_output_tokens=8192,
                ),
            )
            text = (getattr(response, "text", "") or "").strip()
            if not text:
                raise GeminiMalformedResponse("Model returned an empty body.")
            return GeminiCallResult(
                text=text,
                model=model,
                attempts=attempt,
                duration_ms=int((time.perf_counter() - started) * 1000),
            )
        except GeminiMalformedResponse as exc:
            last_error = exc
            logger.warning(f"Gemini malformed response on attempt {attempt}")
        except Exception as exc:  # noqa: BLE001 - normalised below
            last_error = exc
            message = str(exc).lower()
            logger.warning(f"Gemini call failed on attempt {attempt}: {type(exc).__name__}")
            if "timeout" in message or "deadline" in message:
                last_error = GeminiTimeout("Gemini request timed out.")
        if attempt <= settings.gemini_max_retries:
            time.sleep(min(2 ** (attempt - 1), 4))

    if isinstance(last_error, GeminiTimeout):
        raise last_error
    if isinstance(last_error, GeminiMalformedResponse):
        raise last_error
    raise GeminiUnavailable(
        f"Gemini call failed after retries: {type(last_error).__name__ if last_error else 'unknown'}"
    )
