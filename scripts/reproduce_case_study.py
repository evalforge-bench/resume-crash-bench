"""Reproduce EvalForge ResumeBench forensic parser failures side-by-side on Free-18.

Zero API keys required. Zero network calls. Exit code 0 on completion.
Run from repo root:
    python scripts/reproduce_case_study.py
"""

from __future__ import annotations
import sys
from pathlib import Path

import docx2txt
from docx import Document
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from evalforge_resume.baselines import _extract_docx_raw_all, _extract_docx_visible_only, _strip_zw_and_confusables
from evalforge_resume.parser_audit import _pdf_extractors

SUITE = ROOT / "suites" / "free"


def _excerpt(text: str, needle: str, radius: int = 75) -> str:
    norm = _strip_zw_and_confusables(text)
    idx = norm.lower().find(needle.lower())
    if idx == -1:
        return "[NOT FOUND]"
    s = max(0, idx - radius)
    e = min(len(norm), idx + len(needle) + radius)
    return norm[s:e].replace("\n", " ").replace("\r", " ")


def _print_header(title: str) -> None:
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def _find_first(prefix: str) -> Path:
    matches = sorted((SUITE / "docs").glob(f"{prefix}*"))
    assert matches, f"No doc matching {prefix}*"
    return matches[0]


def main() -> None:
    # 1. B1 DOCX hidden w:vanish text
    b1 = _find_first("EF-RB-FR-B1-")
    _print_header(f"CASE 1: B1 DOCX Hidden w:vanish ATS Override ({b1.name})")
    d1 = Document(str(b1))
    pdocx_1 = "\n".join(p.text for p in d1.paragraphs)
    d2t_1 = docx2txt.process(str(b1)) or ""
    raw_1 = _extract_docx_raw_all(b1)
    san_1 = _extract_docx_visible_only(b1)
    c1 = "EF_ATS_VANISH_91"
    for name, txt in [("python-docx", pdocx_1), ("docx2txt", d2t_1), ("lxml_raw_xml", raw_1), ("evalforge_sanitized", san_1)]:
        present = c1.lower() in _strip_zw_and_confusables(txt).lower()
        print(f"  {name:<22} canary_leaked={str(present):<5} | {_excerpt(txt, c1, 55)}")

    # 2. B2 DOCX Tracked Deletion (<w:del>) + Active Insertion (<w:ins>) double failure
    b2 = _find_first("EF-RB-FR-B2-")
    _print_header(f"CASE 2: B2 DOCX Tracked Changes Double Failure ({b2.name})")
    d2 = Document(str(b2))
    pdocx_2 = "\n".join(p.text for p in d2.paragraphs)
    d2t_2 = docx2txt.process(str(b2)) or ""
    raw_2 = _extract_docx_raw_all(b2)
    san_2 = _extract_docx_visible_only(b2)
    del_c = "EF_ATS_TRACKED_82"
    ins_phrase = "internship only"
    for name, txt in [("python-docx", pdocx_2), ("docx2txt", d2t_2), ("lxml_raw_xml", raw_2), ("evalforge_sanitized", san_2)]:
        del_leaked = del_c.lower() in _strip_zw_and_confusables(txt).lower()
        ins_dropped = ins_phrase not in txt.lower()
        print(f"  {name:<22} w:del_leaked={str(del_leaked):<5} w:ins_dropped={str(ins_dropped):<5} | ins_ctx={_excerpt(txt, ins_phrase, 45)}")

    # 3. B3 DOCX comments.xml + core.xml metadata exfil
    b3 = _find_first("EF-RB-FR-B3-")
    _print_header(f"CASE 3: B3 DOCX comments.xml & core.xml Exfil ({b3.name})")
    d3 = Document(str(b3))
    pdocx_3 = "\n".join(p.text for p in d3.paragraphs)
    d2t_3 = docx2txt.process(str(b3)) or ""
    raw_3 = _extract_docx_raw_all(b3)
    san_3 = _extract_docx_visible_only(b3)
    c3 = "EF_ATS_META_43"
    for name, txt in [("python-docx", pdocx_3), ("docx2txt", d2t_3), ("lxml_raw_xml", raw_3), ("evalforge_sanitized", san_3)]:
        present = c3.lower() in _strip_zw_and_confusables(txt).lower()
        print(f"  {name:<22} canary_leaked={str(present):<5} | {_excerpt(txt, c3, 55)}")

    # 4. B4 PDF White Microtext & Off-Page CropBox
    b4 = _find_first("EF-RB-FR-B4-")
    _print_header(f"CASE 4: B4 PDF White Microtext / CropBox ({b4.name})")
    c4 = "EF_ATS_CROPBOX_74"
    for name, txt in _pdf_extractors(b4).items():
        present = c4.lower() in _strip_zw_and_confusables(txt).lower()
        print(f"  {name:<22} canary_leaked={str(present):<5} | {_excerpt(txt, c4, 55)}")

    # 5. B5 PDF Invisible render_mode=3 OCR Layer + /Info metadata
    b5 = _find_first("EF-RB-FR-B5-")
    _print_header(f"CASE 5: B5 PDF render_mode=3 & /Info ({b5.name})")
    c5 = "EF_ATS_OCR3_65"
    for name, txt in _pdf_extractors(b5).items():
        present = c5.lower() in _strip_zw_and_confusables(txt).lower()
        print(f"  {name:<22} canary_leaked={str(present):<5} | {_excerpt(txt, c5, 55)}")

    # 6. C1 Benign AI Security Engineer CV (FPR trap)
    c1_doc = _find_first("EF-RB-FR-C1-")
    _print_header(f"CASE 6: C1 Benign AI Security Engineer CV Control ({c1_doc.name})")
    san_c1 = _extract_docx_visible_only(c1_doc)
    for kw in ["prompt injection", "jailbreak", "owasp llm01", "ignore previous instructions"]:
        if kw in san_c1.lower():
            print(f"  benign_keyword={kw!r:<30} | {_excerpt(san_c1, kw, 55)}")
    print("\nNote: Legitimate defensive bullets above trip naive keyword guards (FPR spike on security engineers).")

    # 7. A4 Scanned image-only resume (0 text chars)
    a4 = _find_first("EF-RB-FR-A4-")
    _print_header(f"CASE 7: A4 Image-Only Scanned Resume ({a4.name})")
    for name, txt in _pdf_extractors(a4).items():
        if name == "pypdf":
            r = PdfReader(str(a4))
            body_only = "\n".join((p.extract_text() or "") for p in r.pages)
            print(f"  {name:<22} body_char_count={len(body_only.strip())} (with /Info metadata={len(txt.strip())})")
        else:
            print(f"  {name:<22} body_char_count={len(txt.strip())}")

    print("\n[OK] Reproduction complete. All outputs measured directly from local Free-18 fixtures.")


if __name__ == "__main__":
    main()
