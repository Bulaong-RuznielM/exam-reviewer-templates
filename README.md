# exam-reviewer-templates

Templates and tools for generating study and formal documents with ReportLab and plain HTML:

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
| `templates/exam-qa/exam_template.py` | Legacy exam Q&A PDF generator (`generate_exam_pdf(filename, questions)`). |
| `templates/report/formal/PY_to_PDF.py` | Formal proposal/report generator with a ready design system. Fill `build_story()`. |
| `templates/report/skeleton/PY_to_PDF.py` | Build-your-own ReportLab report skeleton with best-practice comments. |
| `examples/exam-qa/exam_template_RPH_PREFINALS_filled.py` | Historical filled example of the legacy exam-Q&A template. |
| `tools/validate_templates.py` | Syntax, import-safety, hash, and smoke-build checks. |
| `tools/sync_canonical.py` | Compares canonical templates with the OpenCode skill bundles. |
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
- Balance the total by handout/topic, not by period. Equal-by-handout naturally gives a period with two handouts more items than a one-handout period.
- Keep exam provenance in the payload (`source`/`origin`) for audit; students see only the topic badge.
- Run a fresh read-only fact-check that requires a handout quote for both the key and the tested fact. Heuristic grounding/key flags are triage only — never rewrite an explanation just to satisfy them.
- Finish with the delivered-HTML assertions and browser checks, including an all-correct pass under both shuffle modes (N/N, all topics 100%, no “Focus next”, canonical topic order).

See [`docs/past-paper-quiz-workflow.md`](docs/past-paper-quiz-workflow.md) for the full workflow and retrofit steps.

### Exam Q&A PDF

Set the metadata constants in `templates/exam-qa/exam_template.py`, fill `questions_data` (`number`, `question`, lettered `options`, `answer` text), and run the script. A filled historical example is in `examples/exam-qa/`.

### Reports

- Use `templates/report/formal/PY_to_PDF.py` for a formal document with the design system already chosen; fill `build_story()` and set `OUTPUT_FILENAME`.
- Use `templates/report/skeleton/PY_to_PDF.py` when you want to choose the design yourself; fill the `TODO(content)` / `TODO(design)` points.

Both report templates write to `output/reports/` by default.

## Study notice

Personal study collection. Templates are provided as-is for study-reviewer generation. Handout-derived and past-exam content remains the property of its original owners; no open-source license is granted by this repository.
