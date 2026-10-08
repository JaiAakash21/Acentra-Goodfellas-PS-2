import pytest
import json
import os
from unittest.mock import MagicMock, patch
from carebridge.intelligence.models import ExtractedPage, InstructionType
from carebridge.intelligence.ai_extractor import RealLLMExtractor, MockLLMExtractor, get_llm_extractor

class MockResponse:
    def __init__(self, content):
        self.choices = [MagicMock()]
        self.choices[0].message.content = content

def test_real_llm_extractor_valid_json():
    extractor = RealLLMExtractor("dummy_key")
    # Mock openai.OpenAI
    extractor.client = MagicMock()
    valid_json = json.dumps({
        "instructions": [
            {
                "type": "APPOINTMENT",
                "title": "Cardiology",
                "original_text": "Follow up with cardiology",
                "source_page": 1,
                "source_span": [0, 25],
                "clinical_sensitivity": "LOW"
            }
        ]
    })
    extractor.client.chat.completions.create.return_value = MockResponse(valid_json)
    
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology")]
    instructions, errors = extractor.extract_instructions(pages, "C1")
    
    assert len(instructions) == 1
    assert instructions[0].type == InstructionType.APPOINTMENT
    assert instructions[0].title == "Cardiology"
    assert len(errors) == 0

def test_real_llm_extractor_missing_required_fields():
    extractor = RealLLMExtractor("dummy_key")
    extractor.client = MagicMock()
    invalid_json = json.dumps({
        "instructions": [
            {
                "type": "APPOINTMENT",
                "title": "Cardiology"
                # Missing original_text, source_page, etc.
            }
        ]
    })
    extractor.client.chat.completions.create.return_value = MockResponse(invalid_json)
    
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology")]
    instructions, errors = extractor.extract_instructions(pages, "C1")
    
    # Should catch ValidationError and yield NO instruction, but return an error
    assert len(instructions) == 0
    assert len(errors) == 1
    assert "Validation error" in errors[0]

def test_real_llm_extractor_malformed_json():
    extractor = RealLLMExtractor("dummy_key")
    extractor.client = MagicMock()
    extractor.client.chat.completions.create.return_value = MockResponse("{ bad json")
    
    pages = [ExtractedPage(page_number=1, text="Follow up with cardiology")]
    instructions, errors = extractor.extract_instructions(pages, "C1")
    
    # json.loads fails -> catches Exception -> returns empty list
    assert len(instructions) == 0
    assert len(errors) == 1
    assert "JSON decode error" in errors[0]

@patch.dict(os.environ, {"CAREBRIDGE_LLM_MODE": "MOCK"})
def test_get_llm_extractor_mock():
    extractor = get_llm_extractor()
    assert isinstance(extractor, MockLLMExtractor)

@patch.dict(os.environ, {"CAREBRIDGE_LLM_MODE": "REAL"})
def test_get_llm_extractor_real_no_key():
    if "OPENAI_API_KEY" in os.environ:
        del os.environ["OPENAI_API_KEY"]
    with pytest.raises(ValueError):
        get_llm_extractor()

@patch.dict(os.environ, {"CAREBRIDGE_LLM_MODE": "REAL", "OPENAI_API_KEY": "dummy_key"})
def test_get_llm_extractor_real_with_key():
    extractor = get_llm_extractor()
    assert isinstance(extractor, RealLLMExtractor)
