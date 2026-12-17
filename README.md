# exam-reviewer-templates

> [!WARNING]
> **Personal study repository — not a general-purpose toolkit.**
> This repository is **purely for my own study use**. Everything here — templates, scripts, workflows, naming conventions, and validation assumptions — was made specifically for **myself**, my subjects, my curriculum, and my local setup. **The templates might not work for your use case** without changes. You are welcome to read or adapt them, but no compatibility, support, or fitness for other workflows is promised. Use at your own risk.

Templates and tools I use for generating study and formal documents with ReportLab and plain HTML:

- **Reviewer PDFs** — print-ready study reviewers built from handout sections.
- **Exam Q&A PDFs** — legacy two-column question papers with answers.
- **Formal reports** — proposals, reports, briefs, submissions, and memos.
- **Interactive quizzes** — single-file HTML quiz websites with topic progress, per-topic scoring, and seeded randomization.

This repository contains reusable templates, examples, and validation tools. Generated PDFs are written to ignored `output/` folders and are not committed.

## Repository map

| Path | Purpose |
|---|---|
| `templates/reviewer-pdf/exam_reviewer_template.py` | Canonical reviewer PDF generator. Fill metadata + `reviewer_data`, or call `generate_reviewer_pdf(filename, data, meta)`. |
| `templates/quiz/EXAM_Quiz_Template.html` | Canonical single-file quiz template. Edit only `QUIZ_CONFIG` and `QUESTIONS`. |
| `templates/exam-qa/exam_template.py` | Exam Q&A PDF generator (`generate_exam_pdf(filename, questions, meta)` or `--json`). Validated, section-aware, two-column. |
| `templates/report/formal/PY_to_PDF.py` | Formal proposal/report generator with a ready design system. Fill `build_story()`. |
| `templates/report/skeleton/PY_to_PDF.py` | Build-your-own ReportLab report skeleton with best-practice comments. |
| `examples/exam-qa/exam_template_RPH_PREFINALS_filled.py` | Historical filled example of the legacy exam-Q&A template. |
| `tools/validate_templates.py` | Syntax, import-safety, hash, and smoke-build checks. |
| `tools/sync_canonical.py` | Compares canonical templates with the OpenCode skill bundles (reviewer-pdf, quiz-generator, exam-qa-pdf). |
| `docs/past-paper-quiz-workflow.md` | Workflow and verification checklist for building quizzes from past exam papers. |
| `output/` | Local generated PDFs (ignored by Git except `.gitkeep`). |
| `archive/` | Local-only legacy copies (ignored by Git). |

`MANIFEST.json` is the machine-readable catalog of canonical files. `AGENTS.md` is the operating map for AI agents working in this folder.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
```

The quiz template has no dependencies; open it in any modern browser.

## Validate

```powershell
.\.venv\Scripts\python tools\validate_templates.py
.\.venv\Scripts\python tools\sync_canonical.py
```

## Quick usage

### Reviewer PDF

Set the metadata constants at the top of `templates/reviewer-pdf/exam_reviewer_template.py` (`EXAM_ABBREV`, `EXAM_YEAR_LEVEL`, `EXAM_TERM`, `EXAM_TYPE`, `EXAM_SUBJECT`, `EXAM_SUBJECT_FULL`, `HANDOUTS`), populate `reviewer_data` with `section_header`, `subtitle`, `key_terms`, `enumeration`, `code`, and paragraph blocks, then run the script. Output goes to `output/reviewer/` when driven through `main()` defaults in your copy, or wherever `generate_reviewer_pdf(filename=...)` points.

### Quiz website

Copy `templates/quiz/EXAM_Quiz_Template.html`, edit `QUIZ_CONFIG` and `QUESTIONS` (up to 55 questions; each needs `q`, `options`, 0-based `answer`, `explanation`, and `topic`), and open the file in a browser. Do not edit the quiz engine below the AI edit zone.

**Past-paper source rules.** When questions come from previous exams:

- Keep each valid past question and its choices verbatim, including original grammar and typos.
- Verify the answer key against the handouts, never the circled/highlighted marks alone.
- The tested fact itself must also be in the cited handout. A key that is true in general but absent from the handout is not enough — re-source the item or drop and replace it from the same topic. Never explain around a gap.
- Image-only PDFs need careful visual/OCR reading. Never guess clipped question numbers, missing text, or figure data; drop an item that depends on something unreadable.
- Past-paper photos pasted into chat are not files on disk: materialise them first, map each page to its period/page/item range, and give inventory workers readable image paths. Before the independent fact-check, run the quiz evidence audit against the payload, audit record, and cited handout text.
- Balance the total by handout/topic, not by period. Equal-by-handout naturally gives a period with two handouts more items than a one-handout period.
- Keep exam provenance in the payload (`source`/`origin`) for audit; students see only the topic badge.
- Run a fresh read-only fact-check that requires a handout quote for both the key and the tested fact. Heuristic grounding/key flags are triage only — never rewrite an explanation just to satisfy them.
- Finish with the delivered-HTML assertions and browser checks, including an all-correct pass under both shuffle modes (N/N, all topics 100%, no “Focus next”, canonical topic order).

See [`docs/past-paper-quiz-workflow.md`](docs/past-paper-quiz-workflow.md) for the full workflow and retrofit steps. The `quiz-generator` skill bundles `scripts/extract_chat_images.py` and `scripts/audit_quiz_evidence.py` for inline-image intake and evidence preflight.

### Exam Q&A PDF

Fill the metadata constants (`EXAM_YEAR_LEVEL`, `EXAM_TERM`, `EXAM_TYPE`, `EXAM_SUBJECT`, `HANDOUTS`) and `questions_data` in `templates/exam-qa/exam_template.py`, then run the script. Every metadata field is free text: any year level, term, exam period/type, and subject work with no code changes (`HANDOUTS` is optional provenance printed under the title). Each question needs `number`, `question`, lettered `options`, and `answer` text matching one option; an optional `section` groups items under any heading (`PRELIMS`, `MIDTERM`, `PRE-FINALS`, or anything else). A filled historical example is in `examples/exam-qa/`.

The template validates questions before building (answer must be one of the options, lettered options in order, no duplicate numbers per section), keeps each question with its options and answer in one column, adds a running header on pages 2+ and a `Page X of Y` footer, and writes PDF title/author/subject metadata. `main()` returns the output path; `generate_exam_pdf()` accepts an optional `meta` mapping that overrides the module constants. Positioning uses no `keepWithNext`, and section headings ride with the first question of their section, so no heading is stranded at a column foot.

Drive it from JSON with the script's CLI (the reusable `exam-qa-pdf` skill wraps this workflow):

```powershell
.\.venv\Scripts\python templates\exam-qa\exam_template.py --json payload.json --out output\exam-qa\reviewer.pdf
```

```json
{
  "meta": {"subject": "Principles of Communication", "year_level": "2nd Year", "term": "1st Term",
           "type": "PRELIMS • MIDTERM • PRE-FINALS", "handouts": "01-06"},
  "sections": [
    {"title": "PRELIMS", "questions": [
      {"number": 1, "question": "...", "options": ["A. ...", "B. ...", "C. ...", "D. ..."], "answer": "C. ..."}
    ]}
  ]
}
```

Without `--out`, the filename is `<subject>_<year>_<term>_<type>.pdf` (slug-sanitised and length-capped for Windows) under `output/exam-qa/`; point `--out` at an existing folder to drop the auto-named file there. A payload can also be a bare question list or `{"meta": ..., "questions": [...]}`. CLI metadata flags (`--subject`, `--year`, `--term`, `--type`, `--handouts`) override payload/module values, so a metadata-free question list builds from flags alone. `validate_questions()` and `--no-validate()` cover programmatic callers.

For college study deliverables, follow the same year/term/period tree as the quizzes: write final Exam Q&A PDFs under `<YEAR>\<TERM>\<PERIOD>\EXAMS\EXAM_QA\` — its own folder beside `REVIEWERS` and `HANDOUTS` (cumulative FINALS reviewers go under `FINALS\EXAMS\EXAM_QA\`) — and keep `output/exam-qa/` as the repo-local build default only. The `exam-qa-pdf` skill bundles `scripts/extract_exam_pages.py` and `scripts/audit_examqa_payload.py` for the workflow.

### Reports

- Use `templates/report/formal/PY_to_PDF.py` for a formal document with the design system already chosen; fill `build_story()` and set `OUTPUT_FILENAME`.
- Use `templates/report/skeleton/PY_to_PDF.py` when you want to choose the design yourself; fill the `TODO(content)` / `TODO(design)` points.

Both report templates write to `output/reports/` by default.

## Study notice

Personal study collection — built for and by myself. Templates and tools are provided as-is for my study-reviewer workflow and might not work for your use case without modification. Handout-derived and past-exam content remains the property of its original owners; no open-source license is granted by this repository.
