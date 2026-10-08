import re
from typing import List, Set
from pydantic import BaseModel
from carebridge.intelligence.models import Instruction

class IntegrityResult(BaseModel):
    passed: bool
    violations: List[str]
    preserved_fields: List[str]

CRITICAL_TERMS = {
    # Departments / Providers
    "cardiology", "neurology", "physiotherapy", "orthopedics", "pediatrics", "oncology",
    "dermatology", "psychiatry", "care team", "pcp", "primary care",
    # Tests / Procedures
    "cbc", "mri", "x-ray", "blood test", "ultrasound", "ct scan", "ecg", "ekg",
    # Medications
    "aspirin", "ibuprofen", "tylenol", "lisinopril", "metformin", "amoxicillin", "penicillin",
    # Conditions
    "dizziness", "pain", "fever", "nausea", "swelling", "bleeding", "headache",
    # Relative timing / Exact dates phrases
    "next week", "tomorrow", "today", "tonight", "this morning", "this evening", "month", "year",
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"
}

NEGATIONS = {"not", "no", "don't", "avoid", "never", "stop", "without", "unless"}
CONDITIONALS = {"if", "unless", "only if", "before", "after", "when", "in case"}

def extract_numbers(text: str) -> Set[str]:
    text = text.lower()
    mapping = {
        r'\bonce\b': "1", r'\bone\b': "1",
        r'\btwice\b': "2", r'\btwo\b': "2",
        r'\bthree\b': "3", r'\bthrice\b': "3",
        r'\bfour\b': "4", r'\bfive\b': "5",
        r'\bsix\b': "6", r'\bseven\b': "7",
        r'\beight\b': "8", r'\bnine\b': "9", r'\bten\b': "10",
        r'\bdaily\b': "1", r'\bevery day\b': "1", r'\beveryday\b': "1"
    }
    for k, v in mapping.items():
        text = re.sub(k, v, text)
    return set(re.findall(r'\b\d+(?:\.\d+)?\b', text))

def extract_negations(text: str) -> Set[str]:
    found = set()
    t = text.lower()
    for neg in NEGATIONS:
        if re.search(r'\b' + neg + r'\b', t):
            found.add(neg)
    return found

def extract_conditionals(text: str) -> Set[str]:
    found = set()
    t = text.lower()
    for cond in CONDITIONALS:
        if re.search(r'\b' + cond + r'\b', t):
            found.add(cond)
    return found

def extract_critical_terms(text: str) -> Set[str]:
    found = set()
    t = text.lower()
    for term in CRITICAL_TERMS:
        if term in t:
            found.add(term)
    return found

def validate_instruction_integrity(instruction: Instruction) -> IntegrityResult:
    """
    Validates that a rewritten patient_text preserves the clinically meaning-critical 
    information present in the original_text, and does not invent new critical information.
    """
    if not instruction.patient_text:
        # Trivial pass if no rewrite exists
        return IntegrityResult(passed=True, violations=[], preserved_fields=["N/A"])
        
    orig = instruction.original_text
    pat = instruction.patient_text
    
    orig_nums = extract_numbers(orig)
    pat_nums = extract_numbers(pat)
    
    orig_negs = extract_negations(orig)
    pat_negs = extract_negations(pat)
    
    orig_conds = extract_conditionals(orig)
    pat_conds = extract_conditionals(pat)
    
    orig_terms = extract_critical_terms(orig)
    pat_terms = extract_critical_terms(pat)
    
    violations = []
    preserved_fields = []
    
    # 1. Numbers (Dose, Frequency, Duration, Date)
    if orig_nums != pat_nums:
        violations.append(f"Number mismatch: original {orig_nums}, patient {pat_nums}")
    else:
        preserved_fields.append("numbers")
        
    # 2. Negations
    if orig_negs != pat_negs:
        violations.append(f"Negation mismatch: original {orig_negs}, patient {pat_negs}")
    else:
        preserved_fields.append("negation")
        
    # 3. Conditionals
    if orig_conds != pat_conds:
        violations.append(f"Conditional mismatch: original {orig_conds}, patient {pat_conds}")
    else:
        preserved_fields.append("conditionals")
        
    # 4. Critical Terms (Medication, Provider, Tests, Warning conditions)
    if orig_terms != pat_terms:
        violations.append(f"Critical term mismatch: original {orig_terms}, patient {pat_terms}")
    else:
        preserved_fields.append("critical_terms")
        
    return IntegrityResult(
        passed=len(violations) == 0,
        violations=violations,
        preserved_fields=preserved_fields
    )
