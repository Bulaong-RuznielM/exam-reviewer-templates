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

- **Image-only PDFs have no text layer.** Render pages to images (or OCR) and read the items from the image. Do not guess a clipped question number, missing word, or unreadable choice.
- If a question depends on a figure, table, or value that is missing from the scan and not recoverable from the handout, treat it as illegible and drop it.
- Skip items that are genuinely broken: duplicate choices, no correct choice, two correct choices, or a tested fact absent from the handout.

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
3. **Independent quote-based check:** give a fresh read-only verifier the selected items and the handout text files. Require a handout quote supporting the keyed answer and the tested fact, confirmation that the source/topic maps correctly, and a `NOT FOUND` / `AMBIGUOUS` flag when no quote exists or two answers are defensible.
4. **Artifact check:** re-parse the delivered HTML and assert the exact count, per-source and per-topic counts, `passMark`, provenance counts, and absence of pipeline terms in student-facing text.
5. **Browser check:** opens at Question 1 with no setup screen; navigator count matches; topic jump works; a topic flips to Completed only when every question in it is answered (even with wrong answers); per-topic results match; both shuffle modes keep the keyed answer correct and survive reload/resume; cancel-apply leaves progress untouched; Reset keeps order; both toggles off restores grouped order; mobile layout intact; console clean.
6. **Exhaustive shuffle proof:** build a `q → correct option text` map from the payload and click the matching option for every question under both shuffle modes. Expect N/N, every topic 100%, no “Focus next” on a perfect sweep, and canonical topic order. This loop has caught visual-only regressions (topic reordering and a perfect-score label) that the schema gate cannot see.

## 6. Retrofitting a legacy quiz

When upgrading an existing 45-question quiz rather than replacing its content:

1. Preserve every existing `q`, `options`, `answer`, `explanation`, and `source` exactly; only add `topic`.
2. Derive topic labels from the reviewer/manifest section headers by stripping the `NN Handout N - ` prefix, so quiz and reviewer names match. Map each legacy `source` label to that title; do not fall back to `"General"` when a real title exists.
3. Compare old and new question arrays field-by-field and confirm no change beyond the added `topic`.
4. Rebuild with the current template and run the browser checks. Do not invent `origin` for legacy items that were not sourced from past papers.
