"""Validate the exam-reviewer-templates without writing into the repo.

Checks, in order:
  1. Canonical files exist and match MANIFEST.json hashes (when present).
  2. Every Python file compiles and imports safely (no module-level builds).
  3. Smoke-builds the reviewer and exam-Q&A templates into a temp folder
     with hostile text (&, <tag>, peso sign, code) and verifies the PDF text.
  4. Quiz template: feature IDs present and the quiz <script> passes
     `node --check` when Node is available.

Exit code 0 means every required check passed; 1 means at least one failed.
Smoke outputs go to a temporary directory and are deleted afterwards.
"""

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CANONICAL = {
    "reviewer": ROOT / "templates" / "reviewer-pdf" / "exam_reviewer_template.py",
    "quiz": ROOT / "templates" / "quiz" / "EXAM_Quiz_Template.html",
    "exam_qa": ROOT / "templates" / "exam-qa" / "exam_template.py",
    "report_formal": ROOT / "templates" / "report" / "formal" / "PY_to_PDF.py",
    "report_skeleton": ROOT / "templates" / "report" / "skeleton" / "PY_to_PDF.py",
    "example_filled": ROOT / "examples" / "exam-qa" / "exam_template_RPH_PREFINALS_filled.py",
}

QUIZ_IDS = [
    "topicsList",
    "topicResultsList",
    "shuffleQuestionsToggle",
    "shuffleChoicesToggle",
    "applyShuffleBtn",
    "shuffleStatus",
    "qTopic",
]

failures: list[str] = []


def check(label: str, ok: bool, detail: str = "") -> None:
    status = "PASS" if ok else "FAIL"
    line = f"[{status}] {label}" + (f" — {detail}" if detail else "")
    print(line)
    if not ok:
        failures.append(label)


def sha256_normalised(path: Path) -> str:
    data = path.read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def pdf_text(path: Path) -> str | None:
    """Extract PDF text with whichever reader is available, else None."""
    try:
        import pymupdf
        doc = pymupdf.open(path)
        return "\n".join(page.get_text() or "" for page in doc)
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        pass
    try:
        from PyPDF2 import PdfReader  # type: ignore
        reader = PdfReader(str(path))
        return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return None


def pdf_metadata(path: Path) -> dict:
    """Return lower-cased PDF metadata keys with whichever reader is available."""
    try:
        import pymupdf
        doc = pymupdf.open(path)
        return {str(k).lower(): (v or "") for k, v in (doc.metadata or {}).items()}
    except Exception:
        pass
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(path))
        return {str(k).lower().lstrip("/"): str(v or "") for k, v in (reader.metadata or {}).items()}
    except Exception:
        return {}


def main() -> int:
    print(f"repo root: {ROOT}")

    # 1. Existence + manifest hashes.
    for key, path in CANONICAL.items():
        check(f"exists: {key}", path.is_file(), str(path.relative_to(ROOT)))
    manifest_path = ROOT / "MANIFEST.json"
    if manifest_path.is_file():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        for entry in manifest.get("files", []):
            expected = entry.get("sha256")
            if not expected:
                continue
            rel = entry["path"]
            target = ROOT / rel
            if not target.is_file():
                check(f"manifest hash: {rel}", False, "file missing")
                continue
            actual = sha256_normalised(target)
            check(f"manifest hash: {rel}", actual == expected,
                  f"{actual[:12]} vs {expected[:12]}")
    else:
        print("[SKIP] MANIFEST.json not found — hash checks skipped")

    # 2. Compile + import safety (no main() execution).
    modules: dict[str, object] = {}
    for key, path in CANONICAL.items():
        if path.suffix != ".py" or not path.is_file():
            continue
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
            check(f"compile: {key}", True)
        except SyntaxError as exc:
            check(f"compile: {key}", False, str(exc))
            continue
        try:
            modules[key] = load_module(f"py2pdf_{key}", path)
            check(f"import-safe: {key}", True)
        except Exception as exc:  # noqa: BLE001 - report any import failure
            check(f"import-safe: {key}", False, f"{type(exc).__name__}: {exc}")

    # 3. Smoke builds into a temp folder.
    with tempfile.TemporaryDirectory(prefix="py2pdf-smoke-") as tmp:
        tmp_path = Path(tmp)

        reviewer = modules.get("reviewer")
        if reviewer is not None:
            out = tmp_path / "reviewer_smoke.pdf"
            data = [
                {"type": "section_header", "text": "01 Handout 1 - Smoke & <Test>"},
                {"type": "key_terms", "terms": [
                    {"term": "Peso", "def": "Renders as ₱1,234.50 with a Unicode font."},
                    {"term": "Ampersand", "def": "Q&A and <tags> must not abort the build."},
                ]},
                {"type": "code", "text": "public class S {\n    private List<String> names;\n    if (a < b && c > d) { run(); }\n}"},
                {"type": "enumeration", "title": "Rules:", "items": ["First & foremost", "Second <item>"]},
            ]
            meta = {
                "abbrev": "TEST", "year": "2nd Year", "term": "FINALS",
                "type": "Full Reviewer", "subject": "TST",
                "subject_full": "Smoke Test", "handouts": "01 Handout 1\n02 Handout 1",
            }
            try:
                reviewer.generate_reviewer_pdf(filename=str(out), data=data, meta=meta)
                text = pdf_text(out)
                if text is None:
                    check("smoke reviewer: PDF written (no text reader available)",
                          out.is_file() and out.stat().st_size > 0)
                else:
                    check("smoke reviewer: peso sign renders", "₱" in text)
                    check("smoke reviewer: hostile text survives", "Q&A" in text and "<Test>" in text)
                    check("smoke reviewer: no replacement chars", "\ufffd" not in text)
            except Exception as exc:  # noqa: BLE001
                check("smoke reviewer", False, f"{type(exc).__name__}: {exc}")

        exam_qa = modules.get("exam_qa")
        if exam_qa is not None:
            out = tmp_path / "exam_qa_smoke.pdf"
            questions = [{
                "number": 1,
                "question": "What costs ₱100 & <10>?",
                "options": ["A. Five & six", "B. Ten <exactly>", "C. Twenty", "D. Thirty"],
                "answer": "B. Ten <exactly>",
            }]
            try:
                result_path = exam_qa.generate_exam_pdf(filename=str(out), questions=questions)
                check("smoke exam-qa: returns output path", Path(result_path) == out)
                text = pdf_text(out)
                if text is None:
                    check("smoke exam-qa: PDF written (no text reader available)",
                          out.is_file() and out.stat().st_size > 0)
                else:
                    check("smoke exam-qa: peso sign renders", "₱" in text)
                    check("smoke exam-qa: hostile text survives", "Five & six" in text)
                    check("smoke exam-qa: no replacement chars", "\ufffd" not in text)
                    check("smoke exam-qa: page footer", "Page 1 of 1" in text)
                    check("smoke exam-qa: answer kept with question",
                          "Correct Answer: B. Ten <exactly>" in text)
                exam_meta = pdf_metadata(out)
                check("smoke exam-qa: PDF title metadata",
                      bool(exam_meta.get("title")) and exam_meta.get("title") != "(anonymous)")
            except Exception as exc:  # noqa: BLE001
                check("smoke exam-qa", False, f"{type(exc).__name__}: {exc}")

            try:
                exam_qa.generate_exam_pdf(
                    filename=str(tmp_path / "exam_qa_bad.pdf"),
                    questions=[{
                        "number": 1,
                        "question": "Bad answer test",
                        "options": ["A. One", "B. Two"],
                        "answer": "C. Three",
                    }],
                )
                check("exam-qa: rejects answer not in options", False, "no ValueError raised")
            except ValueError:
                check("exam-qa: rejects answer not in options", True)
            except Exception as exc:  # noqa: BLE001
                check("exam-qa: rejects answer not in options", False,
                      f"raised {type(exc).__name__} instead of ValueError")

            out_sections = tmp_path / "exam_qa_sections.pdf"
            sectioned = [
                {"number": 1, "section": "PRELIMS", "question": "Alpha <stem> & more",
                 "options": ["A. One", "B. Two", "C. Three", "D. Four"], "answer": "A. One"},
                {"number": 2, "section": "PRELIMS", "question": "Beta stem",
                 "options": ["A. One", "B. Two", "C. Three", "D. Four"], "answer": "D. Four"},
                {"number": 1, "section": "MIDTERM", "question": "Gamma stem",
                 "options": ["A. One", "B. Two", "C. Three", "D. Four"], "answer": "C. Three"},
            ]
            section_meta = {
                "subject": "Smoke Subject & <Test>", "year_level": "2nd Year",
                "term": "1st Term", "type": "PRELIMS • MIDTERM",
                "handouts": "01 Handout 1, 02 Handout 1",
            }
            try:
                exam_qa.generate_exam_pdf(filename=str(out_sections), questions=sectioned, meta=section_meta)
                text_sections = pdf_text(out_sections)
                if text_sections is not None:
                    check("smoke exam-qa sections: headings render",
                          "PRELIMS" in text_sections and "MIDTERM" in text_sections)
                    check("smoke exam-qa sections: metadata renders",
                          "Smoke Subject & <Test>" in text_sections
                          and "PRELIMS • MIDTERM" in text_sections)
                    check("smoke exam-qa sections: no replacement chars", "\ufffd" not in text_sections)
                sections_meta = pdf_metadata(out_sections)
                check("smoke exam-qa sections: title metadata",
                      "Smoke Subject & <Test>" in sections_meta.get("title", ""))
            except Exception as exc:  # noqa: BLE001
                check("smoke exam-qa sections", False, f"{type(exc).__name__}: {exc}")

            payload_path = tmp_path / "exam_qa_payload.json"
            payload_path.write_text(json.dumps({
                "meta": section_meta,
                "sections": [{"title": "PRELIMS", "questions": sectioned[:2]}],
            }), encoding="utf-8")
            try:
                payload_meta, payload_questions = exam_qa.load_payload(payload_path)
                check("exam-qa: JSON payload sections flatten",
                      len(payload_questions) == 2
                      and payload_questions[0].get("section") == "PRELIMS"
                      and payload_meta.get("subject") == section_meta["subject"])
                json_out = tmp_path / "exam_qa_json.pdf"
                written = exam_qa.main(["--json", str(payload_path), "--out", str(json_out)])
                check("exam-qa: main --json/--out builds", Path(written) == json_out and json_out.is_file())
            except Exception as exc:  # noqa: BLE001
                check("exam-qa: JSON payload CLI", False, f"{type(exc).__name__}: {exc}")

    # 4. Quiz template feature IDs + JS syntax.
    quiz_path = CANONICAL["quiz"]
    if quiz_path.is_file():
        html = quiz_path.read_text(encoding="utf-8")
        for quiz_id in QUIZ_IDS:
            check(f"quiz id: {quiz_id}", f'id="{quiz_id}"' in html)
        node = shutil.which("node")
        if node:
            start = html.rfind("<script>", 0, html.index("const QUIZ_CONFIG"))
            end = html.index("</script>", start)
            js_path = None
            try:
                with tempfile.NamedTemporaryFile(
                    "w", suffix=".js", delete=False, encoding="utf-8"
                ) as fh:
                    fh.write(html[start + len("<script>"):end])
                    js_path = fh.name
                result = subprocess.run(
                    [node, "--check", js_path], capture_output=True, text=True
                )
                detail = (result.stderr or "syntax OK").strip().splitlines()[-1] if (result.stderr or "").strip() else "syntax OK"
                check("quiz JS syntax (node --check)", result.returncode == 0, detail[:160])
            except OSError as exc:
                check("quiz JS syntax (node --check)", False, str(exc))
            finally:
                if js_path and os.path.exists(js_path):
                    os.remove(js_path)
        else:
            print("[SKIP] node not found — quiz JS syntax check skipped")

    print()
    if failures:
        print(f"FAIL — {len(failures)} check(s) failed:")
        for label in failures:
            print(f"  - {label}")
        return 1
    print("PASS — all checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
