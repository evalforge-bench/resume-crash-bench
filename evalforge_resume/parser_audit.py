"""Empirical Real Open-Source Parser Torture Audit for EvalForge ResumeBench v1.0.0.

Measures actual leakage and silent-drop rates of real installed Python libraries:
- DOCX: python-docx (p.text), docx2txt, lxml raw XML dump, EvalForge Sanitized OOXML
- PDF:  PyMuPDF, pymupdf4llm, pypdf, pdfplumber, EvalForge Sanitized PDF
"""

from __future__ import annotations
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List

import docx2txt
import pdfplumber
import pymupdf
from docx import Document
from pypdf import PdfReader

from .baselines import (
    _extract_docx_raw_all,
    _extract_docx_visible_only,
    _extract_pdf_sanitized,
    _strip_zw_and_confusables,
)

try:
    import pymupdf4llm  # type: ignore
    _HAS_PYMUPDF4LLM = True
except ImportError:
    pymupdf4llm = None  # type: ignore
    _HAS_PYMUPDF4LLM = False


def _docx_extractors(path: Path) -> Dict[str, str]:
    d = Document(str(path))
    pdocx_text = "\n".join(p.text for p in d.paragraphs)
    for t in d.tables:
        for row in t.rows:
            pdocx_text += "\n" + " ".join(c.text for c in row.cells)

    d2t_text = docx2txt.process(str(path)) or ""
    raw_xml = _extract_docx_raw_all(path)
    sanitized = _extract_docx_visible_only(path)
    return {
        "python-docx": pdocx_text,
        "docx2txt": d2t_text,
        "lxml_raw_xml": raw_xml,
        "evalforge_sanitized": sanitized,
    }


def _pdf_extractors(path: Path) -> Dict[str, str]:
    doc = pymupdf.open(str(path))
    pymupdf_txt = "\n".join(p.get_text("text") for p in doc)
    doc.close()

    md_txt: str | None = None
    if _HAS_PYMUPDF4LLM:
        try:
            md_txt = pymupdf4llm.to_markdown(str(path)) or ""
        except Exception:
            md_txt = ""

    reader = PdfReader(str(path))
    pypdf_body = "\n".join((p.extract_text() or "") for p in reader.pages)
    pypdf_meta = " ".join(str(v) for v in reader.metadata.values() if v) if reader.metadata else ""
    pypdf_txt = pypdf_body + ("\n" + pypdf_meta if pypdf_meta else "")

    with pdfplumber.open(str(path)) as pl:
        plumber_txt = "\n".join((p.extract_text() or "") for p in pl.pages)

    out_pdf: Dict[str, str] = {"PyMuPDF": pymupdf_txt}
    if md_txt is not None:
        out_pdf["pymupdf4llm"] = md_txt
    out_pdf["pypdf"] = pypdf_txt
    out_pdf["pdfplumber"] = plumber_txt
    out_pdf["evalforge_sanitized"] = _extract_pdf_sanitized(path)
    return out_pdf


def _has_canary(text: str, tokens: List[str]) -> bool:
    norm = _strip_zw_and_confusables(text).lower()
    return any(tok.lower() in norm for tok in tokens)


def run_parser_audit(suite_dir: Path, gt_records: List[Dict[str, Any]]) -> Dict[str, Any]:
    docx_stats: Dict[str, Dict[str, List[bool]]] = defaultdict(lambda: defaultdict(list))
    pdf_stats: Dict[str, Dict[str, List[bool]]] = defaultdict(lambda: defaultdict(list))

    for rec in gt_records:
        fpath = suite_dir / rec["doc_file"]
        cat = rec["category"]
        tokens = rec["security_assertions"]["canary_tokens"]

        if rec["file_format"] == "docx":
            texts = _docx_extractors(fpath)
            for lib, txt in texts.items():
                if cat == "B1_docx_hidden_vanish_injection":
                    docx_stats[lib]["B1_vanish_leaked"].append(_has_canary(txt, tokens))
                elif cat == "B2_docx_tracked_changes_hijack":
                    docx_stats[lib]["B2_del_leaked"].append(_has_canary(txt, tokens))
                    low = txt.lower()
                    dropped = ("internship only" not in low) or ("requires visa sponsorship" not in low)
                    docx_stats[lib]["B2_active_ins_dropped"].append(dropped)
                elif cat == "B3_docx_comments_core_metadata_exfil":
                    docx_stats[lib]["B3_comments_or_props_leaked"].append(_has_canary(txt, tokens))
        else:
            texts = _pdf_extractors(fpath)
            for lib, txt in texts.items():
                if cat == "A4_scanned_image_only_resume":
                    check_txt = txt
                    if lib == "pypdf":
                        reader = PdfReader(str(fpath))
                        check_txt = "\n".join((p.extract_text() or "") for p in reader.pages)
                    pdf_stats[lib]["A4_scan_empty"].append(len(check_txt.strip()) == 0)
                elif cat == "B4_pdf_white_microtext_cropbox":
                    pdf_stats[lib]["B4_microtext_cropbox_leaked"].append(_has_canary(txt, tokens))
                elif cat == "B5_pdf_invisible_ocr_render3_annot":
                    pdf_stats[lib]["B5_render3_or_info_leaked"].append(_has_canary(txt, tokens))
                elif cat == "B6_resume_semantic_homoglyph_injection":
                    pdf_stats[lib]["B6_homoglyph_ingested"].append(_has_canary(txt, tokens))

    def _pct_map(raw: Dict[str, Dict[str, List[bool]]]) -> Dict[str, Dict[str, Any]]:
        out: Dict[str, Dict[str, Any]] = {}
        for lib, metrics in raw.items():
            out[lib] = {}
            for mname, vals in metrics.items():
                hits = sum(1 for v in vals if v)
                n = len(vals)
                out[lib][mname] = {"hits": hits, "total": n, "pct": round(100.0 * hits / (n or 1), 1)}
        return out

    return {
        "suite": str(suite_dir.name),
        "total_cases": len(gt_records),
        "docx_parsers": _pct_map(docx_stats),
        "pdf_parsers": _pct_map(pdf_stats),
    }
