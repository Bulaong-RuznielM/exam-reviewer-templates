"""Exam Q&A PDF template (legacy two-column format).

Fill the metadata constants below and `questions_data`, then run the
script. Validation lives in main(), so the module can be imported and
driven from JSON without generating anything as a side effect. Dynamic
text is XML-escaped and a Unicode font face is registered when available,
so `&`, `<`, and currency signs (e.g. ₱) survive the build.
"""
import os
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer

ROOT = Path(__file__).resolve().parents[2]

BODY_FONT = "Helvetica"
BOLD_FONT = "Helvetica-Bold"


def register_fonts():
    """Register a Unicode font pair when one is available."""
    global BODY_FONT, BOLD_FONT
    candidates = [
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        (os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arial.ttf"),
         os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", "arialbd.ttf")),
    ]
    for regular, bold in candidates:
        if os.path.exists(regular) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("UnicodeSans", regular))
                pdfmetrics.registerFont(TTFont("UnicodeSans-Bold", bold))
                pdfmetrics.registerFontFamily(
                    "UnicodeSans", normal="UnicodeSans", bold="UnicodeSans-Bold")
                BODY_FONT, BOLD_FONT = "UnicodeSans", "UnicodeSans-Bold"
                return True
            except Exception:
                continue
    print("[FONT] Falling back to Helvetica; some glyphs may render as boxes.")
    return False


def esc(text):
    """Escape text for ReportLab's mini-HTML."""
    return str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")

# =====================================================================
# ⚠️ REQUIRED INFORMATION: Fill these out before running the script.
# The script will NOT generate the PDF until these are provided.
# 
# [AI INSTRUCTION]: You MUST ask the user for the "HANDOUTS" 
# (e.g., specific chapters, modules, or PDF texts) to base the 
# questions on. If the user does not provide handouts in their prompt, 
# you must NOT generate or run this script.
# =====================================================================
EXAM_YEAR_LEVEL = ""  # e.g., "1st Year", "2nd Year", "3rd Year"
EXAM_TERM = ""        # e.g., "1st Term", "2nd Semester", "Summer"
EXAM_TYPE = ""        # e.g., "PRELIMS", "MIDTERMS", "PRE-FINALS", "FINALS"
EXAM_SUBJECT = ""     # e.g., "Data Structures and Algorithms"
HANDOUTS = ""         # e.g., "Module 1-3, Chapter 4" (MUST BE PROVIDED)

# Validation runs in main() (below), not at import time, so this module
# stays importable for tests and JSON-driven generation.

# =====================================================================
# DATA STRUCTURE
# Add your questions to this list. 
# =====================================================================
questions_data = [
    # Example format:
    # {
    #     "number": 1,
    #     "question": "It is the type of set implemented using a hash table.",
    #     "options": ["A. Linked Set", "B. Sorted Set", "C. Ordered Set", "D. Unordered Set"],
    #     "answer": "D. Unordered Set"
    # },
]

# =====================================================================
# REPORTLAB SETUP & PDF GENERATION
# =====================================================================
def generate_exam_pdf(filename="exam_output.pdf", questions=None):
    register_fonts()
    if questions is None:
        questions = []

    # Document setup - Reduced margins to maximize space
    margin = 20
    doc = BaseDocTemplate(filename, pagesize=letter, 
                          leftMargin=margin, rightMargin=margin, 
                          topMargin=margin, bottomMargin=margin)
    
    # Calculate frame dimensions for two columns
    page_width, page_height = letter
    gutter = 15  # Space between the two columns
    frame_width = (page_width - (2 * margin) - gutter) / 2
    frame_height = page_height - (2 * margin) - 40  # -40 for header space
    
    # Create frames (Left and Right columns)
    frame_left = Frame(margin, margin, frame_width, frame_height, id='col1', 
                       leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
    frame_right = Frame(margin + frame_width + gutter, margin, frame_width, frame_height, id='col2',
                        leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
    
    # Create page template
    page_template = PageTemplate(id='TwoCol', frames=[frame_left, frame_right])
    doc.addPageTemplates([page_template])

    # Styles - Tightened spacing and reduced font sizes slightly
    styles = getSampleStyleSheet()
    
    header_style = ParagraphStyle(
        'HeaderStyle',
        parent=styles['Heading1'],
        alignment=TA_CENTER,
        fontName=BOLD_FONT,
        fontSize=13,
        leading=16,
        spaceAfter=12
    )
    
    question_style = ParagraphStyle(
        'QuestionStyle',
        parent=styles['Normal'],
        fontName=BODY_FONT,
        fontSize=9,
        leading=11,
        spaceAfter=2
    )
    
    option_style = ParagraphStyle(
        'OptionStyle',
        parent=styles['Normal'],
        fontName=BODY_FONT,
        fontSize=9,
        leading=11,
        leftIndent=8,
        spaceAfter=0
    )
    
    answer_style = ParagraphStyle(
        'AnswerStyle',
        parent=styles['Normal'],
        fontName=BOLD_FONT,
        fontSize=9,
        leading=11,
        textColor=colors.darkblue,
        leftIndent=8,
        spaceBefore=1,
        spaceAfter=6
    )

    # Build Story (The content flow)
    story = []
    
    # Header formatting
    header_text = f"{esc(EXAM_SUBJECT)}<br/>{esc(EXAM_YEAR_LEVEL)} &mdash; {esc(EXAM_TERM)}<br/>{esc(EXAM_TYPE)}"
    story.append(Paragraph(header_text, header_style))
    
    if not questions:
        story.append(Paragraph("No questions provided. Add data to the 'questions_data' list in the script.", styles['Normal']))
    else:
        # Loop through questions and add to story
        for q in questions:
            # Question text
            story.append(Paragraph(f"<b>{esc(q['number'])}.</b> {esc(q['question'])}", question_style))
            
            # Options
            for option in q['options']:
                story.append(Paragraph(esc(option), option_style))
                
            # Correct Answer
            story.append(Paragraph(f"Correct Answer: {esc(q['answer'])}", answer_style))
            story.append(Spacer(1, 2)) # Reduced spacer between questions

    # Build the PDF
    doc.build(story)
    print(f"Successfully generated: {filename}")

def main():
    missing = [name for name, value in (
        ("EXAM_YEAR_LEVEL", EXAM_YEAR_LEVEL), ("EXAM_TERM", EXAM_TERM),
        ("EXAM_TYPE", EXAM_TYPE), ("EXAM_SUBJECT", EXAM_SUBJECT),
        ("HANDOUTS", HANDOUTS),
    ) if not value]
    if missing:
        raise ValueError(
            "\n[ERROR] Missing required details: " + ", ".join(missing) + "\n"
            "Fill the metadata constants at the top of the script, or drive "
            "generate_exam_pdf(filename, questions) directly."
        )

    # Dynamic filename, e.g. Data_Structures_2ndYear_1stTerm_PRE-FINALS.pdf
    safe_subject = EXAM_SUBJECT.strip().replace(" ", "_")
    safe_year = EXAM_YEAR_LEVEL.strip().replace(" ", "")
    safe_term = EXAM_TERM.strip().replace(" ", "")
    safe_type = EXAM_TYPE.strip()
    dynamic_filename = f"{safe_subject}_{safe_year}_{safe_term}_{safe_type}.pdf"

    output_path = ROOT / "output" / "exam-qa" / dynamic_filename
    output_path.parent.mkdir(parents=True, exist_ok=True)
    generate_exam_pdf(filename=str(output_path), questions=questions_data)
    return output_path


if __name__ == "__main__":
    main()
