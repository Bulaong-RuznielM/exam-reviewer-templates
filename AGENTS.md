# AGENTS.md — exam-reviewer-templates operating map

This folder is the canonical local workspace and Git worktree for the public
`Bulaong-RuznielM/exam-reviewer-templates` repository. Read this file and `MANIFEST.json`
before editing anything.

## Canonical map

| Need | Canonical file | Entry point / edit zone |
|---|---|---|
| Reviewer PDF (study guide) | `templates/reviewer-pdf/exam_reviewer_template.py` | Metadata constants + `generate_reviewer_pdf(filename, data, meta)` |
| Quiz website (HTML) | `templates/quiz/EXAM_Quiz_Template.html` | Edit only `QUIZ_CONFIG` and `QUESTIONS`; never edit the engine below the AI edit zone |
| Exam Q&A PDF (legacy) | `templates/exam-qa/exam_template.py` | Metadata constants + `questions_data`, or `--json payload.json --out file.pdf`; validation lives in `validate_questions()` / `main()`; call `generate_exam_pdf(filename, questions, meta)` |
| Formal report PDF | `templates/report/formal/PY_to_PDF.py` | Fill `build_story()`; set `OUTPUT_FILENAME`; read section 6 rules first |
| Own-design report PDF | `templates/report/skeleton/PY_to_PDF.py` | Fill `TODO(content)` / `TODO(design)` points in `build_story()` |
| Historical filled example | `examples/exam-qa/exam_template_RPH_PREFINALS_filled.py` | Reference only; do not treat as a template |
| Past-paper quiz workflow | `docs/past-paper-quiz-workflow.md` | Source rules, independent fact-check, shuffle proof, legacy retrofit |

`MANIFEST.json` lists the same files with hashes, purposes, and entry points.
`tools/sync_canonical.py` compares the reviewer/quiz/exam-QA templates against
the OpenCode skill bundles (`reviewer-pdf`, `quiz-generator`, `exam-qa-pdf`).

## Rules

- Edit only under `templates/`, `examples/`, `tools/`, and the root docs.
  Never edit `archive/`, `dist/`, `output/`, `.venv/`, or `.git/`.
- One canonical copy per template. Do not reintroduce root-level duplicates
  or a manual “SEND THIS” folder; generate share bundles when needed.
- Repo-local template builds go to `output/reviewer/`, `output/exam-qa/`, or
  `output/reports/`. They are gitignored - never commit them. Final college
  deliverables instead go under the year/term/period tree: quizzes in
  `EXAMS\REVIEWERS\` and Exam Q&A PDFs in their own `EXAMS\EXAM_QA\` folder
  beside `REVIEWERS` and `HANDOUTS` (not on the Desktop by default).
- Quiz payloads: JSON first, inject with the skill/build tooling. Every
  question needs `q`, `options` (exactly 4, bare text), 0-based `answer`,
  `explanation`, and a human-readable `topic`. Maximum 55 questions. Never
  reference option letters in explanations (choices can shuffle).
- Past-exam questions stay verbatim (stem + choices); the answer key is
  verified against the handout, never copied blindly from a circled mark.
  The tested fact itself must be in the cited handout — a true-in-general key
  with no handout support is `NOT FOUND` and must be re-sourced or dropped,
  not explained around. Image-only PDFs need visual/OCR inventory; never
  guess clipped numbers, missing text, or figure data. Balance by
  handout/topic, not by period. Provenance (`source`/`origin`) is audit
  metadata only — students see the topic badge, not exam provenance.
- Report prose: every fact traces to a source; no shipped placeholders;
  verify numbers, names, and dates against the brief/source document.

## Verify before reporting done

```powershell
.\.venv\Scripts\python tools\validate_templates.py
.\.venv\Scripts\python tools\sync_canonical.py
git status --short
```

`validate_templates.py` runs syntax/import checks and smoke-builds the
reviewer and exam-Q&A templates into a temp folder (nothing is written to
the repo). Report exact commands, exit codes, and output paths — never
claim a build succeeded without evidence.

For a filled quiz, also run the source-grounding checks in
`docs/past-paper-quiz-workflow.md`: a fresh read-only verifier quotes the
handout for both the key and the tested fact; heuristic grounding/key flags
are triaged against the handout, never auto-applied. Before the verifier, run
`quiz-generator/scripts/audit_quiz_evidence.py` against the payload, audit, and
handout text. For past papers pasted into chat, materialise the images first
with `quiz-generator/scripts/extract_chat_images.py`. Run the bundled
`quiz-generator/scripts/verify_delivered_quiz.py` on the delivered HTML and
`browser_check_quiz.js` on the delivered flow (canonical and both-shuffle
all-correct sweeps, reload/resume, clean console). For a sibling Exam Q&A
payload/PDF, run `exam-qa-pdf/scripts/audit_examqa_payload.py` and
`gate_exam_qa.py`.

## Known caveats

- `templates/exam-qa/exam_template.py` is a legacy format: options carry
  their own `A.` letters and `answer` is the full answer text. Do not
  “modernize” the filled example in `examples/` to match it.
- `templates/report/formal/PY_to_PDF.py` ships with bracketed placeholders
  in `build_story()` by design; a half-filled copy is unfinished, not broken.
- Unicode glyphs (₱, λ, accents) require the registered Unicode font face;
  if one renders as a box, fix the font registration, not the text.
