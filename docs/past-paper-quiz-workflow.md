# Past-paper quiz workflow

Use this when building an interactive quiz (or updating a legacy one) from previous exam papers instead of writing all questions fresh from handouts.

The target output is a single-file `EXAM_Quiz_Template.html` quiz with up to **55** questions, grouped by topic in handout order. A **cumulative FINALS** quiz normally spans every period through the target exam, but confirm that rule for the curriculum before combining periods.

## 1. Set scope and allocation

- **Periods:** author for the requested year, term, and period (`PRELIMS`, `MIDTERM`, `PRE-FINALS`, `FINALS`). In a cumulative FINALS quiz, combine the earlier periods' papers with any finals material available.
- **Max 55, no minimum:** aim for 55 when enough valid material exists. A legacy 45-question quiz is still valid — never pad a topic just to hit a number.
- **Balance by handout/topic, not by period.** Split the total as evenly as possible across the handout topics and put the remainder on the earliest ones (7 topics → `8/8/8/8/8/8/7`). Equal-by-handout is not equal-by-period: a period with two handouts naturally contributes more selected items than a one-handout period. That is expected.
- **No past paper for a topic?** Keep the earlier topics on actual past-exam items and write style-matched items for the uncovered topic from its handout, using the form of the papers you do have. Mark those items as `style_matched` in provenance.

## 2. Inventory the papers before selecting

For every selected item record: exam period, page, original question number, original stem and choices, the paper's marked answer (audit only), the handout/topic it maps to, the independently verified correct answer, and keep/drop status.

- **Image-only PDFs have no text layer.** Extract the page images once with `exam-qa-pdf/scripts/extract_exam_pages.py` (native embedded image when a page has one; rendered fallback otherwise) and read the items from the image. Do not guess a clipped question number, missing word, or unreadable choice.
- **Chat-pasted images are attachments, not files on disk.** Materialise them with `quiz-generator/scripts/extract_chat_images.py --out-dir <work>/images` (optionally `--message-id` or `--session-id`), then inspect the images and rename pages to `<period>_p<page>_q<start>-<end>.jpg` before briefing inventory workers. Subagents can only read image files on disk.
- **Parallel inventory by period, not by subject.** For multi-period packets (for example 3 exams × 35 items), give fresh-context inventory workers one period per subject and one owned fragment JSON, then merge and validate one subject inventory centrally before authoring. The same merged inventory can feed both the quiz and a sibling Exam Q&A PDF.
- **Pipeline verification.** Queue independent producers on disjoint files in parallel, and start each deliverable's read-only verifier as soon as that producer finishes its candidate — do not wait for all producers.
- If a question depends on a figure, table, or value that is missing from the scan and not recoverable from the handout, treat it as illegible and drop it.
- Skip items that are genuinely broken: duplicate choices, no correct choice, two correct choices, or a tested fact absent from the handout.
- **Flag ambiguity at production time.** If a note records a second defensible option, defective wording, clipping, or missing figure, drop/replace a quiz item immediately; for an Exam Q&A payload set `uncertain: true` immediately. Never leave `uncertain: false` for a verifier to upgrade after the build.

## 3. Keep past questions verbatim; verify the facts

- **Keep stem and choices verbatim**, including original grammar and typos. Do not paraphrase or “clean up” choices.
- **The marked answer is not authoritative.** Read each key against the handouts; if the circled/highlighted answer contradicts the handout, use the handout's answer. Corrections happen in practice, so never copy a circled key unchecked.
- **Source support is stronger than a correct key.** The tested fact must actually be stated in the cited handout, not merely be true in general. If the key is right but the handout never states the fact, re-source the item to a handout that does or drop it and replace it from the same topic. Never write an explanation around the gap.
- **Explain the handout-supported answer normally.** Do not add a “corrected from the exam” meta note; keep the explanation grounded in the handout.
- **No option letters in explanations** (“Option B”, “letter C”): answer choices can be shuffled. Refer to the option's content text instead.
- **One fact per item.** Do not include near-duplicate items that test the same handout sentence twice.

## 4. Topic labels and hidden provenance

- `topic` is the human-readable handout title (for example, “Applications and Software”), never the source code `01`.
- `source` keeps the handout label for coverage checks; the topic drives the Topics panel and Score by Topic results.
- `origin` records provenance for audit only: `past_exam` with period, page, and original question number, or `style_matched` with the handout label. Students see the topic badge and topic progress, never exam provenance.
- Unshuffled order is grouped by topic in handout order unless a source-specific order was requested.

## 5. Independent verification and gates

Schema and heuristic gates catch structural defects; they do not replace source verification.

1. **Schema gate:** exact count (≤ 55), per-source and per-topic counts, valid 0-based answers, four bare options, explanations present, topics required, duplicate-stem checks, answer-distribution sanity.
2. **Grounding/key triage:** run the heuristic checks, then read every flag against the handout. They are lexical heuristics, not authorities: definition, `NOT TRUE`, and `BEST`/`MOST` items routinely get false flags because the explanation mentions distractor wording. Never rewrite an explanation just to satisfy a heuristic.
3. **Evidence audit:** run `quiz-generator/scripts/audit_quiz_evidence.py` against the payload, audit JSON, and handout text (with `--quota`, `--inventory`, `--expect`, and `--require-disposition` for a past-paper set). It checks payload/audit agreement, past-origin and student-mark resolution, and locates every evidence quote in the cited handout. Quote matching tolerates outline bullets and list labels (`•`, `a.`, `b.`, `1.`) and ellipsis-separated parts; any quote it cannot locate is a failure. This is a preflight for the independent verifier, not a substitute.
4. **Independent quote-based check:** give a fresh read-only verifier the selected items and the handout text files. Require a handout quote supporting the keyed answer and the tested fact, confirmation that the source/topic maps correctly, and a `NOT FOUND` / `AMBIGUOUS` flag when no quote exists or two answers are defensible.
5. **Artifact check:** run `quiz-generator/scripts/verify_delivered_quiz.py` against the delivered HTML and payload (with `--quota`, `--topics`, `--inventory`). It brace-parses the actual `QUIZ_CONFIG`/`QUESTIONS` blocks, asserts the HTML matches the payload, exact count, per-source and per-topic counts, integer `passMark`, provenance/origin resolution, grouping, and absence of pipeline terms or option-letter references in student-facing text.
6. **Browser check:** run `quiz-generator/scripts/browser_check_quiz.js` against the delivered HTML and payload. It checks initial load (Q1, no setup screen, navigator and topics), wrong-answer lock, Reset, topic jump, an all-correct canonical sweep, and a both-shuffle sweep with reload/resume (N/N, all topics 100%, no “Focus next”, canonical topic order, clean console). For template changes, also check manually: a topic flips to Completed when every question is answered even with wrong answers; per-topic results match; cancel-apply leaves progress/checkbox state correct; Reset keeps order/settings; both toggles off restores grouped order; mobile layout intact.
7. **Exhaustive shuffle proof:** the browser script’s all-correct loops cover both shuffle modes; keep them when modifying the template. Expect N/N, every topic 100%, no “Focus next”, and canonical topic order. This loop has caught visual-only regressions (topic reordering and a perfect-score label) that the schema gate cannot see.
8. **Sibling Exam Q&A deliverables:** when the same inventory also feeds an Exam Q&A PDF, run `exam-qa-pdf/scripts/audit_examqa_payload.py` on the payload and `exam-qa-pdf/scripts/gate_exam_qa.py` on the PDF. Final PDFs belong under `<YEAR>\<TERM>\<PERIOD>\EXAMS\EXAM_QA\` beside `REVIEWERS` and `HANDOUTS` (cumulative FINALS reviewers go under `FINALS\EXAMS\EXAM_QA\`), not on the Desktop.

## 6. Retrofitting a legacy quiz

When upgrading an existing 45-question quiz rather than replacing its content:

1. Preserve every existing `q`, `options`, `answer`, `explanation`, and `source` exactly; only add `topic`.
2. Derive topic labels from the reviewer/manifest section headers by stripping the `NN Handout N - ` prefix, so quiz and reviewer names match. Map each legacy `source` label to that title; do not fall back to `"General"` when a real title exists.
3. Compare old and new question arrays field-by-field and confirm no change beyond the added `topic`.
4. Rebuild with the current template and run the browser checks. Do not invent `origin` for legacy items that were not sourced from past papers.
