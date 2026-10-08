import fitz  # PyMuPDF
from typing import List
from carebridge.intelligence.models import ExtractedPage

def extract_text_from_pdf(document_bytes: bytes) -> List[ExtractedPage]:
    """
    Extract text from a PDF while preserving page information.
    The extraction layer must NOT interpret the clinical meaning.
    """
    doc = fitz.open(stream=document_bytes, filetype="pdf")
    extracted_pages = []
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text("text")
        
        extracted_pages.append(ExtractedPage(
            page_number=page_num + 1,
            text=text
        ))
        
    return extracted_pages
