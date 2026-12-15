"""Exam Q&A PDF template (legacy two-column format).

Year level, term, exam period/type, subject, and handouts are free-text
metadata: the same template serves any year, term, period, and subject.
Fill the metadata constants below and `questions_data`, then run:

    python exam_template.py

or drive it from a JSON payload (and optional CLI metadata overrides):

    python exam_template.py --json payload.json --out reviewer.pdf
    python exam_template.py --json questions.json --subject "Physics" \
        --year "3rd Year" --term "Summer" --type "FINALS" --out finals.pdf

The payload is either a bare list of questions, or an object with `meta`
and `questions`, or `meta` and `sections` (each section is
`{"title": "PRELIMS", "questions": [...]}`). Each question needs `number`,
`question`, lettered `options`, and an `answer` that matches one of the
options. An optional `section` groups questions under any heading. `meta`
accepts subject, year_level, term, type, and optional handouts.

Validation lives in main() and validate_questions(), so the module can be
imported and driven from JSON without generating anything as a side effect.
Dynamic text is XML-escaped and a Unicode font face is registered when
available, so `&`, `<`, `>`, and currency signs (e.g. ₱) survive the build.
Each question stays together in its column, pages carry a running header and
a "Page X of Y" footer, and the PDF gets title/author/subject metadata.
"""
import argparse
import hashlib
import io
import json
import os
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    HRFlowable,
    KeepTogether,
    PageTemplate,
    Paragraph,
    Spacer,
)

ROOT = Path(__file__).resolve().parents[2]

BODY_FONT = "Helvetica"
BOLD_FONT = "Helvetica-Bold"

MARGIN = 20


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
# [AI] INFORMATION: Fill these out before running the script. Every field is
# free text (any year level, term, exam period/type, subject). For
# reviewer-style builds, ground the questions in the user's handouts and
# pass their names in HANDOUTS (printed under the title when given).
# =====================================================================
EXAM_YEAR_LEVEL = ""  # e.g., "1st Year", "2nd Year", "3rd Year", "Grade 11"
EXAM_TERM = ""        # e.g., "1st Term", "2nd Semester", "Summer"
EXAM_TYPE = ""        # e.g., "PRELIMS", "MIDTERM", "PRE-FINALS", "FINALS"
EXAM_SUBJECT = ""     # e.g., "Data Structures and Algorithms"
HANDOUTS = ""         # optional provenance line, e.g., "Module 1-3, Chapter 4"
OUTPUT_DIR = ""       # optional output folder; empty = <repo>/output/exam-qa

# Validation runs in main() / generate_exam_pdf(), not at import time, so this
# module stays importable for tests and JSON-driven generation.

# =====================================================================
# DATA STRUCTURE
# Add your questions to this list. `number` may be an int or a string
# (e.g. "Prelims 1"); an optional "section" groups items under a heading.
# =====================================================================
questions_data = [
    # Example format:
    # {
    #     "number": 1,
    #     "question": "It is the type of set implemented using a hash table.",
    #     "options": ["A. Linked Set", "B. Sorted Set", "C. Ordered Set", "D. Unordered Set"],
    #     "answer": "D. Unordered Set",
    # },
]

_META_FIELDS = (
    ("subject", "EXAM_SUBJECT"),
    ("year_level", "EXAM_YEAR_LEVEL"),
    ("term", "EXAM_TERM"),
    ("type", "EXAM_TYPE"),
    ("handouts", "HANDOUTS"),
)
_LETTERED_OPTION = re.compile(r"^([A-Za-z])[.)]\s+")
_FILENAME_UNSAFE = re.compile(r'[\x00-\x1f\s\\/:*?"<>|]+')


def resolve_meta(meta=None):
    """Merge an optional meta mapping over the module-level metadata constants."""
    values = meta or {}
    resolved = {}
    for key, constant in _META_FIELDS:
        if values.get(key) is not None:
            value = values[key]
        elif values.get(constant) is not None:
            value = values[constant]
        else:
            value = globals().get(constant, "")
        resolved[key] = str(value).strip()
    return resolved


def validate_questions(questions):
    """Return the question list or raise ValueError listing every problem."""
    if not isinstance(questions, (list, tuple)):
        raise ValueError("questions must be a list of question dictionaries")
    if not questions:
        raise ValueError("no questions provided")
    errors = []
    seen = {}
    for index, question in enumerate(questions, 1):
        label = f"item {index}"
        if not isinstance(question, dict):
            errors.append(f"{label}: expected a dict, got {type(question).__name__}")
            continue
        number = question.get("number")
        if number is None or isinstance(number, bool) or (
                isinstance(number, str) and not number.strip()):
            errors.append(f"{label}: missing or empty 'number'")
        else:
            label = f"item {index} (number {number!r})"
        stem = question.get("question")
        if not isinstance(stem, str) or not stem.strip():
            errors.append(f"{label}: missing or empty 'question'")
        options = question.get("options")
        if not isinstance(options, (list, tuple)) or len(options) < 2:
            errors.append(f"{label}: 'options' must be a list of at least two strings")
            options = []
        else:
            for position, option in enumerate(options, 1):
                if not isinstance(option, str) or not option.strip():
                    errors.append(f"{label}: option {position} is empty or not a string")
            texts = [o.strip() for o in options if isinstance(o, str) and o.strip()]
            duplicates = sorted({t for t in texts if texts.count(t) > 1})
            if duplicates:
                errors.append(f"{label}: duplicate option text {duplicates[0]!r}")
            if texts and len(texts) == len(options) and all(_LETTERED_OPTION.match(o) for o in texts):
                expected = [chr(ord("A") + i) for i in range(len(texts))]
                found = [_LETTERED_OPTION.match(o).group(1).upper() for o in texts]
                if found != expected:
                    errors.append(
                        f"{label}: lettered options must run {expected} in order (got {found})")
        answer = question.get("answer")
        if not isinstance(answer, str) or not answer.strip():
            errors.append(f"{label}: missing or empty 'answer'")
        elif options and answer not in options:
            errors.append(f"{label}: 'answer' is not exactly one of the options: {answer!r}")
        section = question.get("section")
        if section is not None and (not isinstance(section, str) or not section.strip()):
            errors.append(f"{label}: 'section' must be a non-empty string when present")
        if number is not None:
            key = (question.get("section") or "", str(number))
            if key in seen:
                errors.append(f"{label}: duplicate number {number!r} in the same section")
            else:
                seen[key] = index
    if errors:
        raise ValueError("Invalid questions:\n- " + "\n- ".join(errors))
    return list(questions)


def load_payload(path):
    """Read a JSON payload and return (meta, questions)."""
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if isinstance(data, list):
        return {}, data
    if not isinstance(data, dict):
        raise ValueError("payload must be a JSON array of questions or an object")

    meta = data.get("meta") or {}
    if not isinstance(meta, dict):
        raise ValueError("payload 'meta' must be an object")

    if data.get("sections") is not None:
        sections = data["sections"]
        if not isinstance(sections, list):
            raise ValueError("payload 'sections' must be a list")
        questions = []
        for index, section in enumerate(sections, 1):
            if not isinstance(section, dict):
                raise ValueError(f"section #{index} must be an object")
            title = (section.get("title") or section.get("type")
                     or section.get("name") or f"Section {index}")
            items = section.get("questions")
            if items is None:
                items = section.get("items", [])
            if not isinstance(items, list):
                raise ValueError(f"section {title!r} 'questions' must be a list")
            for item in items:
                if not isinstance(item, dict):
                    raise ValueError(f"section {title!r} contains a non-object question")
                question = dict(item)
                question.setdefault("section", str(title))
                questions.append(question)
        return meta, questions

    questions = data.get("questions")
    if questions is None:
        questions = data.get("questions_data", [])
    if not isinstance(questions, list):
        raise ValueError("payload 'questions' must be a list")
    return meta, questions


def _slug(value, fallback):
    """Make a Windows/POSIX-safe filename component."""
    cleaned = _FILENAME_UNSAFE.sub("_", str(value or "").strip()).strip("._ ")
    return cleaned or fallback


def _filename_stem(meta):
    """Default filename stem for any year/term/type/subject, capped for Windows paths."""
    stem = "_".join((
        _slug(meta["subject"], "Subject"),
        _slug(meta["year_level"], "Year"),
        _slug(meta["term"], "Term"),
        _slug(meta["type"], "Exam"),
    ))
    if len(stem) > 150:
        digest = hashlib.sha1(stem.encode("utf-8")).hexdigest()[:8]
        stem = stem[:140].rstrip("._- ") + "_" + digest
    return stem


def _document_title(meta):
    title = " — ".join(p for p in (meta["subject"], meta["type"]) if p) or "Exam Q&A"
    span = ", ".join(p for p in (meta["year_level"], meta["term"]) if p)
    return f"{title} ({span})" if span else title


def _clip(text, max_width, font_name, font_size):
    """Trim text with an ellipsis so it fits max_width points."""
    if pdfmetrics.stringWidth(text, font_name, font_size) <= max_width:
        return text
    ellipsis = "..."
    while text and pdfmetrics.stringWidth(text + ellipsis, font_name, font_size) > max_width:
        text = text[:-1]
    return text.rstrip() + ellipsis


def _build_styles():
    styles = getSampleStyleSheet()
    return {
        "header": ParagraphStyle(
            "HeaderStyle",
            parent=styles["Heading1"],
            alignment=TA_CENTER,
            fontName=BOLD_FONT,
            fontSize=13,
            leading=16,
            spaceAfter=2,
        ),
        "handouts": ParagraphStyle(
            "HandoutsStyle",
            parent=styles["Normal"],
            alignment=TA_CENTER,
            fontName=BODY_FONT,
            fontSize=7.5,
            leading=9.5,
            textColor=colors.HexColor("#4B5563"),
        ),
        "section": ParagraphStyle(
            "SectionStyle",
            parent=styles["Heading2"],
            fontName=BOLD_FONT,
            fontSize=11.5,
            leading=14,
            textColor=colors.HexColor("#1F3A5F"),
            spaceBefore=4,
            spaceAfter=3,
        ),
        "question": ParagraphStyle(
            "QuestionStyle",
            parent=styles["Normal"],
            fontName=BODY_FONT,
            fontSize=9,
            leading=11,
            spaceAfter=2,
        ),
        "option": ParagraphStyle(
            "OptionStyle",
            parent=styles["Normal"],
            fontName=BODY_FONT,
            fontSize=9,
            leading=11,
            leftIndent=8,
            spaceAfter=0,
        ),
        "answer": ParagraphStyle(
            "AnswerStyle",
            parent=styles["Normal"],
            fontName=BOLD_FONT,
            fontSize=9,
            leading=11,
            textColor=colors.darkblue,
            leftIndent=8,
            spaceBefore=1,
            spaceAfter=6,
        ),
        "normal": styles["Normal"],
    }


def _header_flowables(meta, styles):
    lines = []
    if meta["subject"]:
        lines.append(esc(meta["subject"]))
    span = " — ".join(v for v in (meta["year_level"], meta["term"]) if v)
    if span:
        lines.append(esc(span))
    if meta["type"]:
        lines.append(esc(meta["type"]))
    if not lines and not meta["handouts"]:
        return []
    flow = []
    if lines:
        flow.append(Paragraph("<br/>".join(lines), styles["header"]))
    if meta["handouts"]:
        flow.append(Paragraph(f"Handouts: {esc(meta['handouts'])}", styles["handouts"]))
    flow.append(HRFlowable(width="100%", thickness=0.8,
                           color=colors.HexColor("#1F3A5F"),
                           spaceBefore=4, spaceAfter=8))
    return flow


def _question_block(question, styles, section_heading=None):
    """One question (with optional section heading) kept together on a column."""
    block = []
    if section_heading:
        block.append(Paragraph(esc(section_heading), styles["section"]))
    block.append(Paragraph(
        f"<b>{esc(question['number'])}.</b> {esc(question['question'])}", styles["question"]))
    for option in question["options"]:
        block.append(Paragraph(esc(option), styles["option"]))
    block.append(Paragraph(
        f"Correct Answer: {esc(question['answer'])}", styles["answer"]))
    block.append(Spacer(1, 2))
    return KeepTogether(block)


def _build_story(questions, meta, styles):
    story = _header_flowables(meta, styles)
    if not questions:
        story.append(Paragraph(
            "No questions provided. Add data to the 'questions_data' list in the script.",
            styles["normal"]))
        return story
    previous_section = None
    for question in questions:
        section = str(question.get("section") or "").strip()
        heading = section if section and section != previous_section else None
        previous_section = section
        story.append(_question_block(question, styles, heading))
    return story


def _draw_page_furniture(canvas, doc, meta, total_pages):
    """Running header on pages 2+ and a 'Page X of Y' footer."""
    if total_pages is None:
        return
    width, height = doc.pagesize
    gray = colors.HexColor("#4B5563")
    rule = colors.HexColor("#C7D0D9")
    canvas.saveState()
    if doc.page > 1:
        font_size = 7.5
        usable = width - (2 * MARGIN)
        left = _clip(meta["subject"] or meta["type"] or "Exam Q&A",
                     usable * 0.45, BODY_FONT, font_size)
        right_text = "  ·  ".join(
            v for v in (meta["year_level"], meta["term"], meta["type"]) if v)
        right = _clip(right_text, usable * 0.52, BODY_FONT, font_size)
        canvas.setFont(BODY_FONT, font_size)
        canvas.setFillColor(gray)
        canvas.drawString(MARGIN, height - 30, left)
        if right:
            canvas.drawRightString(width - MARGIN, height - 30, right)
        canvas.setStrokeColor(rule)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN, height - 38, width - MARGIN, height - 38)
    canvas.setFont(BODY_FONT, 7.5)
    canvas.setFillColor(gray)
    canvas.drawCentredString(width / 2, 10.5, f"Page {doc.page} of {total_pages}")
    canvas.restoreState()


def _build_document(target, questions, meta, total_pages):
    """Build one pass of the PDF into `target` and return the page count."""
    doc = BaseDocTemplate(
        target,
        pagesize=letter,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title=_document_title(meta),
        author="exam-reviewer-templates",
        subject=" · ".join(v for v in (
            meta["subject"], meta["year_level"], meta["term"], meta["type"]) if v) or "Exam Q&A",
        creator="exam_template.py (exam-reviewer-templates)",
        keywords="exam, Q&A, reviewer",
    )

    page_width, page_height = letter
    gutter = 15  # Space between the two columns
    frame_width = (page_width - (2 * MARGIN) - gutter) / 2
    frame_height = page_height - (2 * MARGIN) - 40  # 40pt plus margin leaves room for the running header

    frame_left = Frame(MARGIN, MARGIN, frame_width, frame_height, id="col1",
                       leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)
    frame_right = Frame(MARGIN + frame_width + gutter, MARGIN, frame_width, frame_height, id="col2",
                        leftPadding=0, bottomPadding=0, rightPadding=0, topPadding=0)

    def on_page(canvas, document):
        _draw_page_furniture(canvas, document, meta, total_pages)

    doc.addPageTemplates([PageTemplate(id="TwoCol", frames=[frame_left, frame_right], onPage=on_page)])
    doc.build(_build_story(questions, meta, _build_styles()))
    return doc.page


def generate_exam_pdf(filename="exam_output.pdf", questions=None, meta=None, validate=True):
    """Render the Exam Q&A PDF and return its path.

    `meta` may override the module-level metadata constants using keys
    subject, year_level, term, type, handouts (or the EXAM_* names).
    """
    register_fonts()
    questions = list(questions or [])
    if validate:
        questions = validate_questions(questions)
    resolved_meta = resolve_meta(meta)

    # Pass 1 counts pages so the footer can print "Page X of Y".
    first_pass = io.BytesIO()
    total_pages = _build_document(first_pass, questions, resolved_meta, total_pages=None)
    _build_document(str(filename), questions, resolved_meta, total_pages=total_pages)
    print(f"Successfully generated: {filename} ({total_pages} pages)")
    return Path(filename)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build an Exam Q&A PDF (legacy two-column format).")
    parser.add_argument("--json", metavar="PATH",
                        help="JSON payload: a question list, or {meta, questions}, or {meta, sections}")
    parser.add_argument("--out", metavar="PATH",
                        help="Output PDF path or folder (default: <repo>/output/exam-qa/<auto-name>.pdf)")
    parser.add_argument("--subject", help="Override EXAM_SUBJECT (any subject)")
    parser.add_argument("--year", "--year-level", dest="year_level",
                        help="Override EXAM_YEAR_LEVEL (any year level)")
    parser.add_argument("--term", help="Override EXAM_TERM (any term)")
    parser.add_argument("--type", dest="exam_type",
                        help="Override EXAM_TYPE (any period/exam type, e.g. PRELIMS, MIDTERM, FINALS)")
    parser.add_argument("--handouts", help="Override HANDOUTS (optional provenance line)")
    parser.add_argument("--no-validate", action="store_true",
                        help="Skip question validation (not recommended)")
    args = parser.parse_args(argv)

    file_meta, questions = {}, list(questions_data)
    if args.json:
        file_meta, questions = load_payload(args.json)

    meta = resolve_meta(file_meta)
    cli_meta = {
        "subject": args.subject, "year_level": args.year_level, "term": args.term,
        "type": args.exam_type, "handouts": args.handouts,
    }
    for key, value in cli_meta.items():
        if value is not None:
            meta[key] = str(value).strip()

    missing = [name for key, name in (
        ("subject", "EXAM_SUBJECT"), ("year_level", "EXAM_YEAR_LEVEL"),
        ("term", "EXAM_TERM"), ("type", "EXAM_TYPE"),
    ) if not meta[key]]
    if missing:
        raise ValueError(
            "\n[ERROR] Missing required details: " + ", ".join(missing) + "\n"
            "Fill the metadata constants at the top of the script, supply them in "
            "the payload 'meta', pass --subject/--year/--term/--type, or drive "
            "generate_exam_pdf(filename, questions, meta) directly."
        )

    if args.out:
        output_path = Path(args.out).expanduser()
        if output_path.is_dir():
            output_path = output_path / f"{_filename_stem(meta)}.pdf"
    else:
        output_dir = Path(OUTPUT_DIR).expanduser() if OUTPUT_DIR else ROOT / "output" / "exam-qa"
        if not output_dir.is_absolute():
            output_dir = ROOT / output_dir
        output_path = output_dir / f"{_filename_stem(meta)}.pdf"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    return generate_exam_pdf(
        filename=str(output_path), questions=questions, meta=meta,
        validate=not args.no_validate,
    )


if __name__ == "__main__":
    main()
