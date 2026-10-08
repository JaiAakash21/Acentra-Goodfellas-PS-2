import fitz  # PyMuPDF
from typing import List
from carebridge.intelligence.models import ExtractedPage, ExtractedBlock

def extract_text_from_pdf(document_bytes: bytes) -> List[ExtractedPage]:
    """
    Extract text from a PDF while preserving page information.
    The extraction layer must NOT interpret the clinical meaning.
    """
    doc = fitz.open(stream=document_bytes, filetype="pdf")
    extracted_pages = []
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        
        # Use blocks to get detailed text chunks
        blocks_data = page.get_text("blocks")
        extracted_blocks = []
        full_text = ""
        current_offset = 0
        
        for block in blocks_data:
            # block[6] == 0 means it's a text block
            if block[6] == 0:
                block_text = block[4]
                block_index = block[5]
                
                char_start = current_offset
                full_text += block_text
                char_end = current_offset + len(block_text)
                
                extracted_blocks.append(ExtractedBlock(
                    page_number=page_num + 1,
                    block_index=block_index,
                    text=block_text.strip(),
                    char_start=char_start,
                    char_end=char_end
                ))
                current_offset = char_end
                
        extracted_pages.append(ExtractedPage(
            page_number=page_num + 1,
            text=full_text,
            blocks=extracted_blocks
        ))
        
    return extracted_pages
