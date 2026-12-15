"""Reviewer PDF template.

Fixed from the original:
  * all user text is XML-escaped before it reaches Paragraph (an `&` or `<`
    used to abort the build)
  * code blocks preserve indentation but still wrap, and are escaped
  * Unicode fonts are registered so peso signs and accents render
  * OUTPUT_FILENAME includes the exam type, so periods cannot overwrite
    each other
  * validation lives in main(), so the module can be imported and driven
    from a JSON payload
  * section headers keep with their body, and each section is bookmarked
"""
import os
import sys

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, CondPageBreak, Flowable, Frame,
                                KeepTogether, ListFlowable, ListItem, PageTemplate,
                                Paragraph, Spacer, Table, TableStyle)

# =====================================================================
# METADATA (AI: fill these, or pass `meta` to generate_reviewer_pdf)
# =====================================================================
EXAM_ABBREV = ""        # e.g. "DATAS_STRUCT", "HCI", "RLW"
EXAM_YEAR_LEVEL = ""    # e.g. "2nd Year"
EXAM_TERM = ""          # e.g. "FINALS", "PRE-FINALS", "PRELIMS"
EXAM_TYPE = ""          # e.g. "Full Reviewer", "Study Guide"
EXAM_SUBJECT = ""       # short code shown in the banner, e.g. "DSA"
EXAM_SUBJECT_FULL = ""  # e.g. "Data Structures and Algorithms"
HANDOUTS = ""           # e.g. "01 Handout 1\n02 Handout 1" (one per line)

BODY_FONT = "Helvetica"
BOLD_FONT = "Helvetica-Bold"


def register_fonts():
    """Prefer a Unicode face so currency signs and accents survive."""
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
    return False


def esc(text):
    """Escape for ReportLab's mini-HTML. Without this, '&' or '<' aborts the build."""
    return (str(text).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def code_to_markup(text):
    """Escape code, keep leading indentation, allow the rest to wrap."""
    out = []
    for line in str(text).split("\n"):
        stripped = line.lstrip(" ")
        indent = len(line) - len(stripped)
        out.append("&nbsp;" * indent + esc(stripped))
    return "<br/>".join(out)


class Bookmark(Flowable):
    """Zero-height flowable that registers a PDF outline entry."""

    def __init__(self, key, title, level=0):
        Flowable.__init__(self)
        self.key = key
        self.title = title
        self.level = level
        self.width = 0
        self.height = 0

    def draw(self):
        self.canv.bookmarkPage(self.key)
        self.canv.addOutlineEntry(self.title, self.key, level=self.level, closed=False)


class NumberedCanvas(canvas.Canvas):
    def __init__(self, *args, **kwargs):
        self.meta = kwargs.pop("meta", {})
        canvas.Canvas.__init__(self, *args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self._decorate(total)
            canvas.Canvas.showPage(self)
        canvas.Canvas.save(self)

    def _decorate(self, page_count):
        meta = self.meta
        subject = meta.get("subject", "")
        subject_full = meta.get("subject_full", "")
        term = meta.get("term", "")
        rtype = meta.get("type", "")
        handouts = meta.get("handouts", "")

        page_w, page_h = self._pagesize
        margin = 36
        banner_h = 42
        banner_y = page_h - banner_h

        self.setFillColor(colors.HexColor("#1A365D"))
        self.rect(0, banner_y, page_w, banner_h, fill=1, stroke=0)

        self.setFillColor(colors.white)
        self.setFont(BOLD_FONT, 15)
        self.drawString(margin, banner_y + 16, esc(f"{subject} {term} REVIEWER").replace("&amp;", "&"))

        self.setFillColor(colors.HexColor("#90CDF4"))
        self.setFont(BODY_FONT, 9)
        self.drawString(margin, banner_y + 6, esc(f"{subject_full} | {rtype}").replace("&amp;", "&"))

        if handouts:
            lines = [ln for ln in handouts.split("\n") if ln.strip()]
            # The banner is only 42pt tall. Showing every handout overflows the
            # page edge, so cap at three lines and summarise the rest.
            if len(lines) > 3:
                lines = lines[:2] + [f"+{len(lines) - 2} more"]
            badge_h = len(lines) * 11 + 6
            badge_w = 86
            badge_x = page_w - margin - badge_w
            badge_y = banner_y + (banner_h - badge_h) / 2
            self.setFillColor(colors.white)
            self.rect(badge_x, badge_y, badge_w, badge_h, fill=1, stroke=0)
            self.setFillColor(colors.HexColor("#1A365D"))
            self.setFont(BOLD_FONT, 7.5)
            y = badge_y + badge_h - 11
            for line in lines:
                self.drawCentredString(badge_x + badge_w / 2, y, line.strip()[:26])
                y -= 11

        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.5)
        self.line(margin, 40, page_w - margin, 40)

        self.setFillColor(colors.HexColor("#718096"))
        self.setFont(BODY_FONT, 8)
        # The footer used to print the first handout regardless of the page,
        # which mislabels every page after section 01.
        self.drawString(margin, 28, esc(f"{subject} {term} Reviewer")[:95].replace("&amp;", "&"))
        self.drawRightString(page_w - margin, 28, f"Page {self._pageNumber} of {page_count}")


def build_styles():
    base = getSampleStyleSheet()
    return {
        "sec": ParagraphStyle(
            "Sec", parent=base["Heading2"], fontName=BOLD_FONT, fontSize=13.5,
            leading=17, textColor=colors.white,
            backColor=colors.HexColor("#1A365D"),
            borderPadding=(6, 8, 6, 8), spaceBefore=14, spaceAfter=12),
        "sub": ParagraphStyle(
            "Sub", parent=base["Heading3"], fontName=BOLD_FONT, fontSize=10.5,
            leading=13, textColor=colors.HexColor("#1A365D"),
            spaceBefore=12, spaceAfter=6, keepWithNext=1),
        "body": ParagraphStyle(
            "Body", parent=base["Normal"], fontName=BODY_FONT, fontSize=9.5,
            leading=13, spaceAfter=6, alignment=TA_LEFT),
        "code": ParagraphStyle(
            "Code", parent=base["Normal"], fontName="Courier", fontSize=8.2,
            leading=10.5, textColor=colors.HexColor("#2D3748"),
            backColor=colors.HexColor("#F7FAFC"),
            borderPadding=(7, 9, 7, 9), spaceAfter=10),
    }


def generate_reviewer_pdf(filename=None, data=None, meta=None):
    meta = dict(meta or {})
    data = data or []
    if not filename:
        filename = "reviewer_output.pdf"

    register_fonts()
    styles = build_styles()

    doc = BaseDocTemplate(
        filename, pagesize=letter,
        leftMargin=36, rightMargin=36, topMargin=58, bottomMargin=56,
        title=meta.get("subject_full", ""), author="")
    frame_w = letter[0] - 72
    frame_h = letter[1] - 58 - 56
    frame = Frame(36, 56, frame_w, frame_h, id="main",
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc.addPageTemplates([PageTemplate(id="Single", frames=[frame])])

    story = []
    section_index = 0

    for item in data:
        kind = item.get("type", "paragraph")

        if kind == "section_header":
            section_index += 1
            title = esc(item["text"])
            key = f"sec{section_index}"
            # CondPageBreak rather than keepWithNext: guarantee breathing room under
            # the header without dragging a whole section onto the next page and
            # stranding the previous one with nothing but banner and footer.
            story.append(CondPageBreak(110))
            story.append(Bookmark(key, item["text"][:80], level=0))
            story.append(Spacer(1, 6))
            story.append(Paragraph(title, styles["sec"]))

        elif kind == "subtitle":
            story.append(Paragraph(esc(item["text"]), styles["sub"]))

        elif kind == "key_terms":
            rows = []
            for term in item["terms"]:
                rows.append([
                    Paragraph(f"<b>{esc(term['term'])}</b>", styles["body"]),
                    Paragraph(esc(term["def"]), styles["body"]),
                ])
            table = Table(rows, colWidths=[132, frame_w - 132], repeatRows=0)
            table.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LINEBELOW", (0, 0), (-1, -2), 0.5, colors.HexColor("#E2E8F0")),
            ]))
            story.append(table)
            story.append(Spacer(1, 8))

        elif kind == "enumeration":
            if item.get("title"):
                story.append(Paragraph(f"<b>{esc(item['title'])}</b>", styles["body"]))
            bullets = [ListItem(Paragraph(esc(text), styles["body"]), leftIndent=14)
                       for text in item["items"]]
            story.append(ListFlowable(
                bullets, bulletType="bullet", start="circle", bulletFontSize=5.5,
                leftIndent=14, bulletColor=colors.HexColor("#2B6CB0")))
            story.append(Spacer(1, 8))

        elif kind == "code":
            story.append(Paragraph(code_to_markup(item["text"]), styles["code"]))

        else:
            story.append(Paragraph(esc(item.get("text", "")), styles["body"]))

    maker = lambda *a, **kw: NumberedCanvas(*a, meta=meta, **kw)  # noqa: E731
    doc.build(story, canvasmaker=maker)
    return filename


def main():
    missing = [name for name, value in (
        ("EXAM_ABBREV", EXAM_ABBREV), ("EXAM_YEAR_LEVEL", EXAM_YEAR_LEVEL),
        ("EXAM_TERM", EXAM_TERM), ("EXAM_TYPE", EXAM_TYPE),
        ("EXAM_SUBJECT", EXAM_SUBJECT), ("EXAM_SUBJECT_FULL", EXAM_SUBJECT_FULL),
        ("HANDOUTS", HANDOUTS),
    ) if not value]
    if missing:
        raise ValueError(
            "\n[ERROR] Missing required metadata: " + ", ".join(missing) + "\n"
            "Fill the variables at the top of the script, or pass `meta=` to "
            "generate_reviewer_pdf()."
        )

    meta = {
        "abbrev": EXAM_ABBREV, "year": EXAM_YEAR_LEVEL, "term": EXAM_TERM,
        "type": EXAM_TYPE, "subject": EXAM_SUBJECT,
        "subject_full": EXAM_SUBJECT_FULL, "handouts": HANDOUTS,
    }
    safe = lambda s: str(s).replace(" ", "").replace("'", "").replace(",", "")  # noqa: E731
    filename = f"{EXAM_ABBREV}_{safe(EXAM_YEAR_LEVEL)}_{safe(EXAM_TERM)}_{safe(EXAM_TYPE)}_Reviewer.pdf"
    print(generate_reviewer_pdf(filename=filename, data=reviewer_data, meta=meta))


if __name__ == "__main__":
    main()
