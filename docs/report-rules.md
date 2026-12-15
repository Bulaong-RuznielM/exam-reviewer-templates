# Report rules (summary)

Short version of the rules embedded in section 6 of
`templates/report/formal/PY_to_PDF.py`. Read that section in full before
filling `build_story()`.

- Every fact traces to a source. No source, no claim — and no number
  without a source.
- Replace every `[PLACEHOLDER]` with a real value from the brief/source,
  or leave it explicitly labeled. A half-filled template is unfinished.
- Verify every number, name, date, and quote against the source document.
- Plain words only. Cut AI vocabulary ("unlock", "elevate", "seamless",
  "robust") and significance inflation.
- State the positive claim. Avoid binary contrasts ("not X, it is Y") and
  negative listings ("not A, not B, but C").
- Active voice: every sentence names the actor doing the action.
- No em dashes. Use a period, comma, colon, or parentheses instead.
- Keep the palette small (dark slate accent, near-black text, muted gray);
  verify every text/background pair meets WCAG AA contrast.
- Say what the document is for (proposal, report, brief, submission, memo)
  and match the source's section order and labels. Add no section the
  source lacks.
- Before delivery: run the script, open the PDF, confirm currency signs
  and accented letters render (not boxes), and work the delivery
  checklist at the end of the formal template.
