"""Compare canonical templates against the OpenCode skill bundles.

Covers the reviewer, quiz, and exam-QA templates. Read-only. Normalises
CRLF -> LF before hashing so line-ending differences between checkouts do
not register as drift. Exit 1 only when a *required* bundle differs or is
missing; the legacy clone comparison is optional and is skipped when that
checkout no longer exists.
"""

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HOME = Path.home()

PAIRS = [
    (
        ROOT / "templates" / "reviewer-pdf" / "exam_reviewer_template.py",
        HOME / ".config" / "opencode" / "skills" / "reviewer-pdf" / "scripts" / "template" / "exam_reviewer_template.py",
        True,
    ),
    (
        ROOT / "templates" / "quiz" / "EXAM_Quiz_Template.html",
        HOME / ".config" / "opencode" / "skills" / "quiz-generator" / "scripts" / "template" / "EXAM_Quiz_Template.html",
        True,
    ),
    (
        ROOT / "templates" / "exam-qa" / "exam_template.py",
        HOME / ".config" / "opencode" / "skills" / "exam-qa-pdf" / "scripts" / "template" / "exam_template.py",
        True,
    ),
    (
        ROOT / "templates" / "reviewer-pdf" / "exam_reviewer_template.py",
        HOME / "Desktop" / "GitHub" / "exam-reviewers" / "exam_reviewer_template.py",
        False,
    ),
    (
        ROOT / "templates" / "quiz" / "EXAM_Quiz_Template.html",
        HOME / "Desktop" / "GitHub" / "exam-reviewers" / "EXAM_Quiz_Template.html",
        False,
    ),
]


def normalised_sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def main() -> int:
    failures = 0
    for local, remote, required in PAIRS:
        label = f"{local.relative_to(ROOT)}  vs  {remote}"
        if not remote.is_file():
            if required:
                print(f"[FAIL] {label} — bundle missing")
                failures += 1
            else:
                print(f"[SKIP] {label} — optional checkout not present")
            continue
        if not local.is_file():
            print(f"[FAIL] {label} — local canonical missing")
            failures += 1
            continue
        ok = normalised_sha(local) == normalised_sha(remote)
        print(f"[{'MATCH' if ok else 'DIFF'}] {label}")
        if not ok and required:
            failures += 1
    print()
    print("PASS — canonical templates match the skill bundles" if failures == 0
          else f"FAIL — {failures} required comparison(s) differ or are missing")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
