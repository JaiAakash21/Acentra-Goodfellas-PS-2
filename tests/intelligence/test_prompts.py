from carebridge.intelligence.prompts import SYSTEM_PROMPT, JSON_SCHEMA

def test_prompt_rules_present():
    prompt = SYSTEM_PROMPT.lower()
    assert "diagnose" in prompt, "Prompt must explicitly forbid diagnosis"
    assert "recommend treatment" in prompt, "Prompt must explicitly forbid treatment recommendations"
    assert "change medication" in prompt, "Prompt must explicitly forbid medication changes"
    assert "invent" in prompt or "no invention" in prompt, "Prompt must explicitly forbid invented facts/dates"
    assert "evidence required" in prompt, "Prompt must require source evidence"
    assert "source_page" in prompt and "source_span" in prompt and "original_text" in prompt, "Prompt must specify evidence fields"
    assert "json" in prompt, "Prompt must specify JSON output"
    
def test_json_schema_present():
    assert "instructions" in JSON_SCHEMA
    assert "type" in JSON_SCHEMA
    assert "title" in JSON_SCHEMA
    assert "original_text" in JSON_SCHEMA
    assert "source_span" in JSON_SCHEMA
