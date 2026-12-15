# Exam Reviewers

Reusable templates for building study-review materials from handouts, lecture notes, and previous exam papers.

This repository contains **templates only** — not the generated reviewer PDFs or filled quiz websites. Copy a template, fill in your content, and generate your own reviewer.

| Template | Purpose | Output |
|---|---|---|
| [`exam_reviewer_template.py`](#reviewer-pdf-template) | Print-ready reviewer PDF | `.pdf` |
| [`EXAM_Quiz_Template.html`](#quiz-website-template) | Interactive multiple-choice quiz | `.html` |

---

## Reviewer PDF template

`exam_reviewer_template.py` generates a print-ready reviewer PDF (US Letter) with a subject banner, paginated footers, and PDF bookmarks for each handout section.

### Requirements

- Python 3
- ReportLab

```bash
pip install reportlab
```

### Fill in the metadata

At the top of the script, set:

| Variable | Example | Used for |
|---|---|---|
| `EXAM_ABBREV` | `"DATAS_STRUCT"`, `"HCI"` | Output filename |
| `EXAM_YEAR_LEVEL` | `"2nd Year"` | Output filename |
| `EXAM_TERM` | `"FINALS"`, `"PRE-FINALS"`, `"PRELIMS"`, `"MIDTERM"` | Output filename / banner |
| `EXAM_TYPE` | `"Full Reviewer"`, `"Study Guide"` | Output filename |
| `EXAM_SUBJECT` | `"DSA"` | Short code in the banner |
| `EXAM_SUBJECT_FULL` | `"Data Structures and Algorithms"` | Banner, PDF title |
| `HANDOUTS` | `"01 Handout 1\n02 Handout 1"` | Banner subtitle (capped on the page) |

The output filename includes the term/type, for example:

```text
DATAS_STRUCT_2ndYear_FINALS_FullReviewer_Reviewer.pdf
```

### Add content

Populate `reviewer_data` with block dictionaries, one section per handout:

```python
reviewer_data = [
    {"type": "section_header", "text": "01 Handout 1 - Introduction"},
    {"type": "subtitle", "text": "Key ideas to review"},
    {
        "type": "key_terms",
        "terms": [
            {"term": "Stack", "def": "A last-in, first-out structure."},
        ],
    },
    {
        "type": "enumeration",
        "title": "Characteristics:",
        "items": ["Item one", "Item two"],
    },
    {"type": "code", "text": "public class Main {\n    // ...\n}"},
    {"type": "paragraph", "text": "Closing notes."},
]
```

Supported block types: `section_header`, `subtitle`, `key_terms`, `enumeration`, `code`, and any other type falls back to a plain paragraph.

### Run it

```bash
python exam_reviewer_template.py
```

> Validation runs in `main()` (`if __name__ == "__main__"`), so the module can also be imported and driven from your own generator: call `generate_reviewer_pdf(filename=..., data=reviewer_data, meta={...})` instead of editing the globals.

### Notes

- **Text is escaped** for ReportLab's mini-HTML — `&`, `<`, and `>` in content will not abort the build.
- **Code blocks** preserve leading indentation and wrap long lines.
- **Unicode fonts** (Liberation Sans / DejaVu Sans / Arial, depending on platform) are registered when available, so peso signs (₱), Greek letters, and accented characters render instead of boxes.
- **Pagination:** section headers use `CondPageBreak(110)` so a header never strands the previous page with only banner/footer text.
- **Page chrome:** the footer prints the subject + term, never a single fixed handout name.

---

## Quiz website template

`EXAM_Quiz_Template.html` is a single-file interactive quiz (HTML/CSS/JavaScript, no dependencies). Open it in any modern browser — no server or build step required.

### Fill in your questions

Edit the two blocks at the top of the `<script>`:

1. **`QUIZ_CONFIG`**
   - `title` — descriptive, unique name (e.g. `"Principles of Communication - FINALS Reviewer"`). It drives the saved-progress storage key, so each quiz keeps its own progress.
   - `subtitle` — optional line under the title.
   - `storageKey` — leave empty for an auto-generated key, or set a stable one.
   - `passMark` — percentage used in result messages (default `75`).

2. **`QUESTIONS`** — up to **55** items. Every question needs:

   ```js
   {
     q: "Question text",
     options: ["Option A text", "Option B text", "Option C text", "Option D text"],
     answer: 2,                 // 0-based index of the correct option
     explanation: "Why this answer is correct.",
     topic: "Communication Systems"   // required — drives the Topics panel
     // optional: source: "01", origin: { ... }
   }
   ```

   - Store **bare option text** — do not prefix options with `A.` / `B.`; the app renders the letters.
   - `answer` is a **0-based integer index** into `options`.
   - `topic` is a human-readable title (e.g. one per handout). A missing topic falls back to `"General"` only for backward compatibility.
   - `source` (handout label) and `origin` (provenance, e.g. past exam period/question) are optional audit metadata; the UI ignores them.
   - Group questions by topic in handout order unless a source-specific order is requested.
   - Explanations should never refer to option letters (`"Option B"`) — choices can be shuffled. Refer to the option's content instead.

> Do not modify the quiz engine below the "AI EDIT ZONE" — validation, storage, navigation, theming, and the results view are fixed. Only `QUIZ_CONFIG` and `QUESTIONS` are meant to be filled in.

### Features

- **Topics panel** — one clickable row per topic showing `Not started` / `In progress` / `Completed`, answered count, correct count, remaining count, and a progress bar. Clicking a topic jumps to its first unanswered question (or its first question if completed, for review). A topic is **Completed** when every question in it has been answered, regardless of correctness; the score stays separate. Each question also shows a topic badge.
- **Score by Topic** — Final Results add a per-topic breakdown (`correct/total · %`, `answered/total`). Topics below `passMark` are flagged **Review**; the lowest-scoring topic is flagged **Focus next**.
- **Randomize** — a collapsed panel with two independent toggles, **Shuffle question order** and **Shuffle answer choices** (both off by default), plus **Apply & Reload**:
  - Applying generates a new seeded order and reloads. If answers already exist, it confirms first (a fresh attempt starts; cancel leaves your progress untouched).
  - A normal refresh/reopen keeps the same order and resumes saved progress.
  - **Reset Quiz** clears answers but keeps the current order/settings. Turning both toggles off and applying restores the original grouped order.
- **Saved progress** — answers, current question, and submitted state persist in `localStorage`, auto-invalidated when the question set changes. The theme choice (dark/light) is shared across quizzes.
- **Keyboard shortcuts** — `←` / `→` to navigate; `1–4` or `A–D` to answer.

### Working rules

- Questions come from the source material first (exam papers, handouts/modules). When reusing past exams, keep the original question and choices verbatim; only the answer key is verified against the handouts — if a circled mark contradicts the handout, the handout wins.
- Invented filler questions belong at the end, following the style of the source, and only when the source pool runs short of the 55-question maximum — never pad a set just to hit a number.
- No setup screen or filtering: the quiz opens at Question 1 with every question active.

---

## Repository layout

```text
exam-reviewers/
├── README.md
├── exam_reviewer_template.py
└── EXAM_Quiz_Template.html
```

---

## Notice

Personal study collection. Templates are provided as-is for study-reviewer generation. Handout-derived and past-exam content remains the property of its original owners; no open-source license is granted by this repository.
