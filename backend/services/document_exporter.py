from pathlib import Path
from xml.sax.saxutils import escape

from docx import Document
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer


def text_to_pdf(content: str, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    story = []
    for line in content.split("\n"):
        if line.strip():
            story.append(Paragraph(escape(line), styles["Normal"]))
        else:
            story.append(Spacer(1, 6))
    SimpleDocTemplate(path, pagesize=A4).build(story)


def text_to_docx(content: str, path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    document = Document()
    for line in content.split("\n"):
        document.add_paragraph(line)
    document.save(path)
