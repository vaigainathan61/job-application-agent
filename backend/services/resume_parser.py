import io

import fitz
from docx import Document


def extract_pdf_text(content: bytes) -> str:
    with fitz.open(stream=content, filetype="pdf") as doc:
        return "\n".join(page.get_text() for page in doc)


def extract_docx_text(content: bytes) -> str:
    document = Document(io.BytesIO(content))
    return "\n".join(paragraph.text for paragraph in document.paragraphs)


def extract_text(filename: str, content: bytes) -> str:
    extension = filename.rsplit(".", 1)[-1].lower()
    if extension == "pdf":
        text = extract_pdf_text(content)
    elif extension == "docx":
        text = extract_docx_text(content)
    else:
        raise ValueError("Unsupported file type: expected PDF or DOCX")
    if not text.strip():
        raise ValueError("No text could be extracted from this file")
    return text
