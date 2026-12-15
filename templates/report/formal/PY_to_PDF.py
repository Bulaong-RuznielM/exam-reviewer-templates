"""
Generic PDF Generator -- TEMPLATE

PURPOSE
=======
Produce a formal PDF for any of these document types: policy proposal,
report, brief, submission, memo. The page chrome, styles, and typography
are set up. The content is empty. Fill build_story() with the user's
content.

READ FIRST
==========
Read section 6 of this file (embedded rules R-01 to R-40, distilled from
the anti-slop / stop-slop skill set) and docs/report-rules.md at the repo
root before writing any prose or choosing any style. Read section 6
before editing build_story().

PIPELINE (five steps)
=====================
1. READ the user's brief. Identify the document type, author, recipient,
   date, subject, and source document (if any).
2. FILL build_story() top to bottom. Every [PLACEHOLDER] gets a real
   value from the source, or stays labeled as a placeholder.
3. VERIFY every number, name, date, and quote against the source.
4. RUN `python this_file.py`. Confirm the PDF exists and renders any
   special characters (currency signs, accented letters).
5. RUN the delivery checklist in section 10.

SHORT RULES (full rules in section 6)
=====================================
- Every fact traces to a source (R-17, R-36, R-38).
- Replace every [PLACEHOLDER] with a real value or leave it labeled
  (R-23, R-38).
- The em dash character is banned. Use a period, comma, colon, or
  parentheses (R-02).
- State the positive claim. Binary contrasts ("not X, it is Y") and
  negative listings ("not A, not B, but C") are tells (stop-slop).
- Plain words only. AI vocabulary (unlock, elevate, seamless, robust) is
  a tell (R-16).
- Active voice. Every sentence names the actor doing the action
  (stop-slop, phrases.md).
"""

import os
from datetime import date
from pathlib import Path
from reportlab.lib.pagesizes import LETTER
from reportlab.lib.units import inch
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle,
    PageBreak
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont


# ============================================================
# 1. FONTS
# ============================================================
# Keep this block as-is. It tries Unicode-capable fonts first so currency
# signs (peso, euro, pound) and accented letters render. A Helvetica
# fallback renders them as boxes.
#
# Best practices:
# - Keep the fallback chain. Different machines have different fonts.
# - Test the output: open the PDF and look at any non-ASCII character.
# - If a currency sign is a box, install Liberation Sans (Linux), Arial
#   (Windows), or DejaVu Sans (all platforms), then re-run.
#
# R-06: typeface chosen for readability, not aesthetics. Helvetica or a
# Unicode equivalent is fine. A display font is a tell.

BODY_FONT = "Helvetica"
BOLD_FONT = "Helvetica-Bold"


def register_fonts():
    global BODY_FONT, BOLD_FONT
    candidates = [
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        (os.environ.get("WINDIR", "C:\\Windows") + "\\Fonts\\arial.ttf",
         os.environ.get("WINDIR", "C:\\Windows") + "\\Fonts\\arialbd.ttf"),
    ]
    for reg, bold in candidates:
        if os.path.exists(reg) and os.path.exists(bold):
            try:
                pdfmetrics.registerFont(TTFont("UnicodeSans", reg))
                pdfmetrics.registerFont(TTFont("UnicodeSans-Bold", bold))
                pdfmetrics.registerFontFamily(
                    "UnicodeSans", normal="UnicodeSans", bold="UnicodeSans-Bold")
                BODY_FONT, BOLD_FONT = "UnicodeSans", "UnicodeSans-Bold"
                print(f"[FONT] Using {reg}")
                return
            except Exception:
                pass
    print("[FONT] Falling back to Helvetica. If a currency sign renders as "
          "a box, install a Unicode font.")


# ============================================================
# 2. DESIGN CONSTANTS
# ============================================================
# Palette rules:
# - R-29: 2-3 core colors plus 1 accent.
# - R-25: every text/background pair meets WCAG AA (4.5:1 normal, 3:1
#   large).
# - R-31: every color needs a one-line reason, written next to the
#   constant.
#
# Current values and reasons:
#   ACCENT (#2c3e50): dark slate. Used for headers, table header,
#                     running header. Passes AA on white (10.46:1).
#   TEXT   (#1a1a1a): near-black body text. Passes AA on white (17.41:1).
#   MUTED  (#666666): secondary text and footer. Passes AA on white
#                     (5.74:1).
#   BORDER (#cccccc): table grid lines. Non-text, no contrast rule.
#   LIGHT_BG (#f5f5f5): alternating table row. Non-text, no contrast rule.
#
# Verify a new pair with a WCAG contrast checker before shipping;
# both pairs above must pass AA for normal text (4.5:1).

ROOT = Path(__file__).resolve().parents[3]

# Output PDF basename (written under output/reports/). Change per document.
OUTPUT_FILENAME = "report.pdf"

PAGE_W, PAGE_H = LETTER
MARGIN_L = 1.0 * inch
MARGIN_R = 1.0 * inch
MARGIN_T = 1.0 * inch
MARGIN_B = 0.9 * inch

ACCENT = colors.HexColor("#2c3e50")
TEXT   = colors.HexColor("#1a1a1a")
MUTED  = colors.HexColor("#666666")
BORDER = colors.HexColor("#cccccc")
LIGHT_BG = colors.HexColor("#f5f5f5")

# Running header text shown on page 2 onward.
RUNNING_HEADER = "[DOCUMENT TITLE]"

# Footer text shown on every page. Fill with a disclaimer appropriate to
# the document (e.g. "Draft for discussion only", "Prepared for [Recipient]",
# "Not an official [Agency] document").
FOOTER_TEXT = "[DISCLAIMER TEXT]"


# ============================================================
# 3. DOCUMENT TEMPLATE (page chrome)
# ============================================================
# Two page templates:
#   "Cover" is page 1. Footer only, no running header.
#   "Body" is page 2 onward. Running header, page number, footer.
#
# afterPage() switches from Cover to Body once page 1 finishes. Keep that
# call in place.
#
# Best practices:
# - A letterhead with a real organization name, seal, or coat of arms is
#   only appropriate when the user is an officer of that organization
#   (R-23, R-37). A student or independent author imitating an official
#   letterhead is a liability.
# - Logos only with the user's instruction (R-23).
# - The running header, footer, and page numbers are the identity motif.
#   Keep all three.

class ReportDoc(BaseDocTemplate):
    def __init__(self, filename, **kw):
        BaseDocTemplate.__init__(self, filename, pagesize=LETTER, **kw)
        frame_w = PAGE_W - MARGIN_L - MARGIN_R
        frame_h = PAGE_H - MARGIN_T - MARGIN_B

        self.addPageTemplates([
            PageTemplate(
                id="Cover",
                frames=[Frame(MARGIN_L, MARGIN_B, frame_w, frame_h,
                              id="cover")],
                onPage=self._cover_chrome),
            PageTemplate(
                id="Body",
                frames=[Frame(MARGIN_L, MARGIN_B, frame_w, frame_h,
                              id="body")],
                onPage=self._body_chrome),
        ])

    def afterPage(self):
        if self.page == 1:
            self._handle_nextPageTemplate("Body")

    def _cover_chrome(self, canvas, doc):
        canvas.saveState()
        canvas.setFont(BODY_FONT, 7)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(PAGE_W / 2, 0.5 * inch, FOOTER_TEXT)
        canvas.restoreState()

    def _body_chrome(self, canvas, doc):
        canvas.saveState()
        canvas.setFont(BOLD_FONT, 8)
        canvas.setFillColor(ACCENT)
        canvas.drawString(
            MARGIN_L, PAGE_H - 0.55 * inch, RUNNING_HEADER)
        canvas.drawRightString(
            PAGE_W - MARGIN_R, PAGE_H - 0.55 * inch, f"Page {doc.page}")
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(
            MARGIN_L, PAGE_H - 0.62 * inch,
            PAGE_W - MARGIN_R, PAGE_H - 0.62 * inch)
        canvas.setFont(BODY_FONT, 7)
        canvas.setFillColor(MUTED)
        canvas.drawCentredString(PAGE_W / 2, 0.45 * inch, FOOTER_TEXT)
        canvas.restoreState()


# ============================================================
# 4. STYLES
# ============================================================
# Change font sizes only with a stated reason (R-31). Hierarchy:
#   cover_title    19pt bold     one per document, the main title
#   cover_subtitle 11pt regular  one per document
#   eyebrow        10pt bold     small label above the title
#   h1             11.5pt bold   section headings
#   body           10pt regular  justified, about 75 chars per line
#   block_label     9pt bold     cover metadata label
#   block_value    10pt regular  cover metadata value
#   note            8pt regular  small print, muted color

def build_styles():
    return {
        "eyebrow": ParagraphStyle(
            "eyebrow", fontName=BOLD_FONT, fontSize=10, leading=13,
            alignment=TA_CENTER, textColor=ACCENT, spaceAfter=10),
        "cover_title": ParagraphStyle(
            "cover_title", fontName=BOLD_FONT, fontSize=19, leading=24,
            alignment=TA_CENTER, textColor=TEXT, spaceAfter=8),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle", fontName=BODY_FONT, fontSize=11, leading=15,
            alignment=TA_CENTER, textColor=MUTED, spaceAfter=24),
        "block_label": ParagraphStyle(
            "block_label", fontName=BOLD_FONT, fontSize=9, leading=12,
            alignment=TA_LEFT, textColor=ACCENT, spaceAfter=2),
        "block_value": ParagraphStyle(
            "block_value", fontName=BODY_FONT, fontSize=10, leading=14,
            alignment=TA_LEFT, textColor=TEXT, spaceAfter=8),
        "h1": ParagraphStyle(
            "h1", fontName=BOLD_FONT, fontSize=11.5, leading=15,
            spaceBefore=14, spaceAfter=6, textColor=ACCENT),
        "body": ParagraphStyle(
            "body", fontName=BODY_FONT, fontSize=10, leading=14.5,
            alignment=TA_JUSTIFY, spaceAfter=6, textColor=TEXT),
        "note": ParagraphStyle(
            "note", fontName=BODY_FONT, fontSize=8, leading=11,
            alignment=TA_LEFT, textColor=MUTED),
    }


# ============================================================
# 5. METRICS TABLE HELPER
# ============================================================
# Use this when the source has a metrics, comparison, or summary table.
# Pass a list of rows. The first row is the header. Use only rows and
# numbers from the source (R-17). When a source cell is empty, pass "TBD".
#
# Example:
#   table_data = [
#       ["Metric", "Baseline", "Target"],
#       ["[Metric 1]", "[baseline]", "[target]"],
#   ]
#   story.append(make_metrics_table(table_data))

def make_metrics_table(table_data):
    tbl = Table(table_data, colWidths=[2.3 * inch, 1.6 * inch, 1.9 * inch])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), ACCENT),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), BOLD_FONT),
        ("FONTNAME", (0, 1), (-1, -1), BODY_FONT),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, LIGHT_BG]),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    return tbl


# ============================================================
# 6. EMBEDDED RULES (READ BEFORE WRITING build_story BODY)
# ============================================================
# Every sentence and every visual decision should pass the checks below.
# Load the full skills for edge cases. This section covers 90% of the
# failures.
#
# ------------------------------------------------------------
# 6.1 FACTS AND EVIDENCE
# ------------------------------------------------------------
# Every number, name, date, quote, and claim traces to a source.
# When the source has no figure, show no figure (R-17, R-36, R-38).
# Fabricated specifics (invented numbers, names, testimonials, security
# claims) are defects, not shortcuts (R-36, antislop-copywriting,
# "Fabricated Specifics").
# Speculative gap-filling ("the company was likely founded in the 1990s")
# is a guess dressed as fact (antislop-copywriting, "Speculative
# Gap-Filling").
# Weasel attributions ("Experts say", "industry observers") name no one
# and prove nothing (antislop-copywriting, "Weasel Attributions").
#
# ------------------------------------------------------------
# 6.2 VOCABULARY
# ------------------------------------------------------------
# Plain words only. AI vocabulary (unlock, elevate, empower, delve,
# showcase, testament, journey, robust, game-changer, seamless,
# cutting-edge, revolutionary, next-level) is a tell (R-16,
# antislop-copywriting, "Empty AI Vocabulary").
# Significance inflation ("marking a pivotal moment", "a new era of",
# "testament to") is ceremony where content should be
# (antislop-copywriting, "Significance Inflation").
# Empty claims ("Trusted by thousands", "industry-leading",
# "world-class") fill the space a real customer name or figure should
# occupy (antislop-copywriting, "Empty Claims and Social Proof with No
# Evidence").
# Adverbs (-ly words, "really", "just", "literally", "actually",
# "genuinely", "simply") add no meaning (stop-slop, phrases.md,
# "Adverbs").
# Filler phrases ("in order to" for "to", "due to the fact that" for
# "because", "at this point in time" for "now") inflate the sentence
# (antislop-copywriting, "Filler Phrases").
# Excessive hedging ("could potentially possibly") is evasive
# (antislop-copywriting, "Excessive Hedging").
#
# ------------------------------------------------------------
# 6.3 PUNCTUATION AND FORMAT
# ------------------------------------------------------------
# The em dash character (U+2014) is banned. Use a period, comma, colon,
# or parentheses (R-02).
# Double hyphens used as em dashes (" -- ") are the same tell
# (antislop-copywriting, "Em Dashes").
# List items use sentence case, not Title Case on every word
# (antislop-copywriting, "Title Case in List Elements").
# Quotation marks do the work of quoting, dialogue, or citation. Scare
# quotes and emphasis quotes are tells (antislop-copywriting,
# "Excessive Quotation Marks").
# Emojis lead no heading. A heading says what it is
# (antislop-copywriting, "Emojis in Headings").
# ALL CAPS inside a paragraph is shouting. Write the emphasis into the
# sentence (antislop-copywriting, "All-Caps Emphasis").
#
# ------------------------------------------------------------
# 6.4 STRUCTURE AND VOICE
# ------------------------------------------------------------
# State the positive claim. Binary contrasts ("not X, it is Y",
# "The answer isn't X. It's Y.") and negative listings ("not A, not B,
# but C") are formulaic reframes (stop-slop, structures.md,
# "Binary Contrasts", "Negative Listing").
# Active voice. Every sentence names the actor doing the action. "The
# team fixed it", not "it was fixed" (stop-slop, phrases.md, "Passive
# Voice").
# Inanimate subjects perform only inanimate verbs. A decision does not
# emerge. A person decides (stop-slop, structures.md, "False Agency").
# No narrator-from-a-distance. Put the reader in the room (stop-slop,
# structures.md, "Narrator-from-a-Distance").
# No throat-clearing openers ("Here's the thing", "The real X is",
# "Let me be clear", "It turns out") (stop-slop, phrases.md,
# "Throat-Clearing Openers").
# No emphasis crutches ("Full stop.", "Let that sink in.", "This
# matters because", "Make no mistake") (stop-slop, phrases.md,
# "Emphasis Crutches").
# No rhetorical setups ("What if X?", "Here's what I mean:",
# "Think about it:") (stop-slop, structures.md, "Rhetorical Setups").
# No meta-commentary ("In this section, we'll...", "As we'll see...",
# "The rest of this essay explains...") (stop-slop, phrases.md,
# "Meta-Commentary").
# No chatbot closers ("I hope this helps!", "Let me know if you have
# any questions") (antislop-copywriting, "Chatbot Closers").
# No fake-candid openers ("Honestly?", "Let's be honest", "Real talk")
# (antislop-copywriting, "Fake-Candid Openers").
# No temporal runway clichés ("In today's fast-paced world", "In an
# increasingly digital landscape") padding openings
# (antislop-copywriting, "Temporal Runway Clichés").
# No generic positive conclusions ("The future looks bright",
# "Exciting times lie ahead"). End on the last concrete fact
# (antislop-copywriting, "Generic Positive Conclusion").
# No theatrical takeaways ("Read that again.", "Let that sink in.",
# "The takeaway is simple:") (antislop-copywriting, "Theatrical
# Takeaways").
# No staccato drama (a run of short fragments for emphasis)
# (antislop-copywriting, "Staccato Drama").
# No aphorism formulas ("X is the language of Y", "X is the currency
# of Z") (antislop-copywriting, "Aphorism Formulas").
# No false ranges ("from X to Y" where X and Y are not on a meaningful
# scale) (antislop-copywriting, "False Ranges").
# No forced rule of three. Real lists have the number of items the
# content requires (antislop-copywriting, "Rule of Three Overuse").
#
# ------------------------------------------------------------
# 6.5 RHYTHM
# ------------------------------------------------------------
# Mix short and long sentences. A run of sentences at the same length
# is metronomic (stop-slop, "Rhythm Patterns").
# Paragraph endings vary. Not every paragraph lands on a punchy
# one-liner (stop-slop, "Rhythm Patterns").
# Two items beat three. Three-item lists are usually filler
# (stop-slop, "Rhythm Patterns").
#
# ------------------------------------------------------------
# 6.6 LAYOUT AND IDENTITY
# ------------------------------------------------------------
# Every color, layout, and typeface choice has a one-line reason,
# written in a comment (R-31).
# 2-3 core colors plus 1 accent (R-29).
# Every text/background pair meets WCAG AA: 4.5:1 for normal text, 3:1
# for large text (R-25).
# Section order follows the source. No sections added to fill a
# template (R-05, C-3, antislop/SKILL.md).
# No AI template layout: hero + 3 cards, "How It Works" always 3 steps,
# fake terminal window, uniform section rhythm (R-05).
# Identity is deliberate: a specific palette, a typeface chosen for a
# reason, a composition built around the actual content (R-20).
# The design does not clone a popular product without instruction
# (R-30).
#
# ------------------------------------------------------------
# 6.7 PLACEHOLDERS AND ASSETS
# ------------------------------------------------------------
# No visual assets (logos, avatars, profile photos, seals, coats of
# arms) without the user's instruction (R-23).
# When the user cannot be asked, use a clear placeholder
# ([LOGO], [REAL DATA]) and do not disguise it as final (R-23, R-38).
# Every [PLACEHOLDER] stays visible until it is replaced with a real
# value.
#
# ------------------------------------------------------------
# 6.8 CONFLICTS WITH USER DIRECTION
# ------------------------------------------------------------
# A user's writing sample that uses em dashes is a direction, not agent
# copy. Name the character, name the rule, ask (R-37,
# antislop-copywriting, "Voice calibration").
# When the source has a rule violation, flag it to the user before
# changing (R-37).


# ============================================================
# 7. CONTENT -- FILL THIS SECTION
# ============================================================
# This is the only function the next AI edits. Everything above is done.
#
# STEP-BY-STEP
# ------------
# 7a. Fill the cover. Keep every block label. Replace every [PLACEHOLDER]
#     with a real value, or leave it labeled.
# 7b. Copy body sections from the source, in the source's order.
# 7c. Add the metrics table if the source has one.
# 7d. Write the conclusion. End on the last concrete fact.
# 7e. Keep the signature block as written, only replacing placeholders.

def build_story():
    s = build_styles()
    story = []

    # ===== 7a. COVER PAGE =====
    # Replace:
    #   [EYEBROW]      the small label above the title. Examples:
    #                  POLICY PROPOSAL, REPORT, BRIEF, STUDENT SUBMISSION.
    #   [TITLE]        the main title.
    #   [SUBTITLE]     one-line scope or time period.
    #   [AUTHOR]       the author's name.
    #   [ORGANIZATION] the author's organization.
    #   [RECIPIENT]    the recipient or office.
    #   [DATE]         a formatted date, or leave the dynamic date below.
    #   [SUBJECT]      one line describing the ask.
    #   [DISCLAIMER]   a short statement of the document's status.
    #
    # Each story.append below is a placeholder. Replace with real content.

    story.append(Spacer(1, 0.4 * inch))
    story.append(Paragraph("[EYEBROW]", s["eyebrow"]))
    story.append(Paragraph("[TITLE]", s["cover_title"]))
    story.append(Paragraph("[SUBTITLE]", s["cover_subtitle"]))
    story.append(HRFlowable(
        width="100%", thickness=1, color=BORDER,
        spaceBefore=0, spaceAfter=24))

    story.append(Paragraph("Submitted by", s["block_label"]))
    story.append(Paragraph(
        "[AUTHOR]<br/>[ORGANIZATION]", s["block_value"]))
    story.append(Paragraph("Submitted to", s["block_label"]))
    story.append(Paragraph("[RECIPIENT]", s["block_value"]))
    story.append(Paragraph("Date", s["block_label"]))
    story.append(Paragraph(
        date.today().strftime("%d %B %Y"), s["block_value"]))
    story.append(Paragraph("Subject", s["block_label"]))
    story.append(Paragraph("[SUBJECT]", s["block_value"]))
    story.append(HRFlowable(
        width="100%", thickness=1, color=BORDER,
        spaceBefore=12, spaceAfter=12))
    story.append(Paragraph("[DISCLAIMER]", s["note"]))
    story.append(PageBreak())

    # ===== 7b. BODY SECTIONS =====
    # For each section in the source, append the heading and each
    # paragraph:
    #
    #   story.append(Paragraph("I. SECTION HEADING", s["h1"]))
    #   story.append(Paragraph("First paragraph.", s["body"]))
    #   story.append(Paragraph("Second paragraph.", s["body"]))
    #
    # Match the source's section order and labels. Add no section that
    # the source lacks.

    # ===== 7c. METRICS TABLE (only if the source has one) =====
    # Uncomment and fill:
    #
    # table_data = [
    #     ["Metric", "Baseline", "Target"],
    #     ["[Metric 1]", "[baseline]", "[target]"],
    #     ["[Metric 2]", "[baseline]", "[target]"],
    # ]
    # story.append(make_metrics_table(table_data))

    # ===== 7d. CONCLUSION =====
    # One or two paragraphs. State what the document asks for. End on the
    # last concrete fact.

    # ===== 7e. SIGNATURE BLOCK (keep as written) =====
    # Only replace the placeholders. The line, spacing, and
    # "Respectfully submitted," stay. Add an email address when the user
    # provides one.
    story.append(Spacer(1, 24))
    story.append(Paragraph("Respectfully submitted,", s["body"]))
    story.append(Spacer(1, 30))
    story.append(HRFlowable(
        width=2.5 * inch, thickness=0.5, color=BORDER,
        spaceBefore=0, spaceAfter=4, hAlign="LEFT"))
    story.append(Paragraph(
        "[AUTHOR]<br/>[ORGANIZATION]<br/>[Email Address]",
        s["body"]))

    return story


# ============================================================
# 8. BUILD
# ============================================================

def main():
    print("Registering fonts...")
    register_fonts()

    output_path = ROOT / "output" / "reports" / OUTPUT_FILENAME
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = ReportDoc(str(output_path))
    story = build_story()

    print("Building PDF...")
    doc.build(story)
    print(f"[DONE] Created: {output_path}")


if __name__ == "__main__":
    main()


# ============================================================
# 10. DELIVERY CHECKLIST
# ============================================================
# Run every line before saying "done". When any line is false, fix the
# file and re-run.
#
# [ ] R-02: search the file for the em dash character. Replace every hit
#     with a period, comma, colon, or parentheses.
# [ ] R-17: every number traces to a source. No source, no number.
# [ ] R-23: every placeholder either filled with a real value or left
#     explicitly labeled.
# [ ] R-25: contrast verified for every text/background pair with a
#     WCAG contrast checker; every pair passes AA for normal text.
# [ ] R-29: palette stays at ACCENT + TEXT + MUTED.
# [ ] R-31: every new color, layout, or typeface has a one-line reason
#     in a comment.
# [ ] R-35: `python this_file.py` ran without errors. The PDF exists.
# [ ] R-36: no fabricated claim, name, date, or statistic.
# [ ] R-38: every placeholder visible to the user as a placeholder.
# [ ] Font: every currency sign and accented letter renders correctly. If
#     one shows as a box, install Liberation Sans, DejaVu Sans, or Arial,
#     then re-run.
# [ ] Cover: every block label (Submitted by, Submitted to, Date,
#     Subject) has a value or a labeled placeholder.
# [ ] Body: the running header appears on page 2 and later, not on the
#     cover.
# [ ] Body: the footer disclaimer appears on every page.
# [ ] Signature block: name and email are the user's, or labeled
#     placeholders.
# [ ] Read the PDF aloud. When a sentence sounds like a press release, a
#     pull quote, or an AI summary, rewrite it (stop-slop, "Cut
#     quotables").
#
# When any box is unchecked, keep working. A half-filled template is
# unfinished.
