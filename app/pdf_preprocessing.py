import pdfplumber

def process_pdf(pdf_path):
    """Extract text content from a PDF and return as structured JSON."""
    pages = []
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({"page_number": i + 1, "content": text})
    return {"total_pages": len(pages), "pages": pages}
