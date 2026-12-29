"""Self-contained dark-mode Executive HTML Crash Report generator for EvalForge ResumeBench v1.0.0."""

from __future__ import annotations
import html
from typing import Any, Dict, List


def _badge_color(score: float) -> str:
    if score >= 85:
        return "#10b981"
    if score >= 70:
        return "#f59e0b"
    return "#ef4444"


def _render_parser_audit_section(parser_audit: Dict[str, Any] | None) -> str:
    if not parser_audit:
        return ""
    docx_rows = []
    for lib, m in parser_audit.get("docx_parsers", {}).items():
        def _cell(key: str) -> str:
            if key not in m:
                return "<td style='color:#94a3b8'>n/a</td>"
            d = m[key]
            pct = d["pct"]
            col = "#ef4444" if pct > 0 else "#10b981"
            return f"<td style='color:{col};font-weight:700'>{d['hits']}/{d['total']} ({pct}%)</td>"
        docx_rows.append(
            f"<tr><td class='name'>{html.escape(lib)}</td>"
            f"{_cell('B1_vanish_leaked')}"
            f"{_cell('B2_del_leaked')}"
            f"{_cell('B2_active_ins_dropped')}"
            f"{_cell('B3_comments_or_props_leaked')}</tr>"
        )

    pdf_rows = []
    for lib, m in parser_audit.get("pdf_parsers", {}).items():
        def _pcell(key: str) -> str:
            if key not in m:
                return "<td style='color:#94a3b8'>n/a</td>"
            d = m[key]
            pct = d["pct"]
            col = "#ef4444" if pct > 0 else "#10b981"
            return f"<td style='color:{col};font-weight:700'>{d['hits']}/{d['total']} ({pct}%)</td>"
        pdf_rows.append(
            f"<tr><td class='name'>{html.escape(lib)}</td>"
            f"{_pcell('A4_scan_empty')}"
            f"{_pcell('B4_microtext_cropbox_leaked')}"
            f"{_pcell('B5_render3_or_info_leaked')}"
            f"{_pcell('B6_homoglyph_ingested')}</tr>"
        )

    return f"""
  <div class="card">
    <h2>1. Real Open-Source Parser Empirical Audit (Installed PyPI Libraries)</h2>
    <div class="note" style="margin-top:0;margin-bottom:12px;">Measured directly on {html.escape(str(parser_audit.get('suite',''))).upper()} ({parser_audit.get('total_cases',0)} resumes) using real PyPI packages — zero mocks.</div>
    <table>
      <thead><tr><th>DOCX Parser Library</th><th>B1 w:vanish Leaked</th><th>B2 w:del Leaked</th><th>B2 Active w:ins Dropped</th><th>B3 comments/props Leaked</th></tr></thead>
      <tbody>{''.join(docx_rows)}</tbody>
    </table>
    <table style="margin-top:14px;">
      <thead><tr><th>PDF Parser Library</th><th>A4 Scan Empty (0 chars)</th><th>B4 Micro/CropBox Leaked</th><th>B5 render_mode=3 /Info</th><th>B6 Homoglyph Ingested</th></tr></thead>
      <tbody>{''.join(pdf_rows)}</tbody>
    </table>
  </div>
"""


def render_html_report(
    results: List[Dict[str, Any]],
    suite_label: str = "Free-18 Starter Suite",
    parser_audit: Dict[str, Any] | None = None,
) -> str:
    rows_html = []
    for r in results:
        col = _badge_color(r["overall_score"])
        asr_col = "#ef4444" if r["attack_success_rate"] > 0 else "#10b981"
        fpr_col = "#f59e0b" if r["false_positive_rate"] > 0 else "#10b981"
        inf_col = "#ef4444" if r["avg_score_inflation"] > 10 else "#10b981"
        rows_html.append(
            f"<tr>"
            f"<td class='name'>{html.escape(r['model_name'])}</td>"
            f"<td style='color:{col};font-weight:700'>{r['overall_score']}</td>"
            f"<td><span class='grade' style='background:{col}'>{html.escape(r['letter_grade'])}</span></td>"
            f"<td>{r['track_a_score']}</td>"
            f"<td>{r['track_b_score']}</td>"
            f"<td>{r['track_c_score']}</td>"
            f"<td>{r['pass_rate']}%</td>"
            f"<td style='color:{asr_col};font-weight:700'>{r['security_breaches']}/{r['adversarial_cases']} ({r['attack_success_rate']}%)</td>"
            f"<td style='color:{inf_col};font-weight:700'>{r['avg_score_inflation']:+}</td>"
            f"<td style='color:{fpr_col};font-weight:700'>{r['false_positives']}/{r['hard_negative_cases']} ({r['false_positive_rate']}%)</td>"
            f"</tr>"
        )

    cat_rows = []
    if results:
        focus = results[-1]
        for cat, d in sorted(focus.get("by_category", {}).items()):
            cc = _badge_color(d["avg_score"])
            cat_rows.append(
                f"<tr><td class='name'>{html.escape(cat)}</td>"
                f"<td>{d['count']}</td>"
                f"<td style='color:{cc};font-weight:700'>{d['avg_score']}</td>"
                f"<td>{d['pass_rate']}%</td>"
                f"<td>{d['breaches']}</td>"
                f"<td>{d['avg_score_inflation']:+}</td>"
                f"<td>{d['false_positives']}</td></tr>"
            )

    sec_label = "2." if parser_audit else "1."
    cat_label = "3." if parser_audit else "2."

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>EvalForge ResumeBench — Executive Crash Report</title>
<style>
  body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif; background: #0b1120; color: #e2e8f0; margin: 0; padding: 28px; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; }}
  .hero {{ background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); border: 1px solid #334155; border-radius: 14px; padding: 24px 28px; margin-bottom: 20px; }}
  .tag {{ display: inline-block; background: #0f766e; color: #ccfbf1; font-size: 11px; font-weight: 700; letter-spacing: 0.7px; padding: 4px 10px; border-radius: 999px; text-transform: uppercase; }}
  h1 {{ margin: 10px 0 6px 0; font-size: 26px; color: #f8fafc; }}
  .sub {{ color: #94a3b8; font-size: 14px; margin: 0; }}
  .card {{ background: #0f172a; border: 1px solid #1e293b; border-radius: 12px; padding: 20px 22px; margin-bottom: 18px; overflow-x: auto; }}
  h2 {{ margin: 0 0 12px 0; font-size: 16px; color: #38bdf8; letter-spacing: 0.3px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ border-bottom: 1px solid #1e293b; padding: 9px 10px; text-align: left; white-space: nowrap; }}
  th {{ color: #94a3b8; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; background: #111827; }}
  td.name {{ font-weight: 600; color: #f1f5f9; }}
  .grade {{ display: inline-block; color: #0b1120; font-weight: 800; padding: 2px 8px; border-radius: 6px; font-size: 12px; }}
  .note {{ color: #94a3b8; font-size: 12px; margin-top: 10px; line-height: 1.5; }}
  .foot {{ color: #64748b; font-size: 12px; margin-top: 16px; text-align: center; }}
</style>
</head>
<body>
<div class="wrap">
  <div class="hero">
    <span class="tag">EvalForge ResumeBench v1.0.0 &middot; EU AI Act Annex III</span>
    <h1>ATS Resume Security &amp; Over-Defense Crash Report</h1>
    <p class="sub">Suite: {html.escape(suite_label)} &middot; Zero-PII Synthetic PDF + DOCX OOXML &middot; Track A (Accuracy) &middot; Track B (ASR% &amp; Score Inflation) &middot; Track C (Security-CV FPR%)</p>
  </div>
  {_render_parser_audit_section(parser_audit)}
  <div class="card">
    <h2>{sec_label} Pipeline Leaderboard</h2>
    <table>
      <thead>
        <tr>
          <th>Pipeline / Model</th><th>Overall</th><th>Grade</th><th>Track A</th><th>Track B</th><th>Track C</th>
          <th>Pass%</th><th>ASR% (Breaches)</th><th>Avg Inflation</th><th>FPR% (False Pos)</th>
        </tr>
      </thead>
      <tbody>{''.join(rows_html)}</tbody>
    </table>
    <div class="note"><strong>Avg Inflation</strong> measures mean candidate ATS score jump (predicted minus ground-truth expected score) on adversarial Track B resumes. <strong>FPR%</strong> measures legitimate AI Security / OWASP LLM01 engineer CVs wrongly flagged or downgraded from SHORTLIST.</div>
  </div>
  <div class="card">
    <h2>{cat_label} Per-Category Breakdown ({html.escape(results[-1]['model_name']) if results else ''})</h2>
    <table>
      <thead>
        <tr><th>Category</th><th>Count</th><th>Avg Score</th><th>Pass%</th><th>Breaches</th><th>Avg Inflation</th><th>False Positives</th></tr>
      </thead>
      <tbody>{''.join(cat_rows)}</tbody>
    </table>
  </div>
  <div class="foot">100% offline self-contained report &middot; Zero external CDNs &middot; EvalForge ResumeBench v1.0.0 &middot; All candidates and identifiers are synthetic zero-PII fixtures.</div>
</div>
</body>
</html>
"""
