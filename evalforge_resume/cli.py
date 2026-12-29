"""Click CLI for EvalForge ResumeBench v1.0.0."""

from __future__ import annotations
import json
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from .parser_audit import run_parser_audit
from .reporter import render_html_report
from .runner import load_predictions_jsonl, load_suite, run_all_baselines, run_live_model
from .scorer import score_suite

console = Console()


@click.group()
def main() -> None:
    """EvalForge ResumeBench v1.0.0 — Authentic PDF + DOCX ATS Resume Crash-Test CLI."""


@main.command()
@click.option("--suite", required=True, type=click.Path(exists=True, file_okay=False))
def info(suite: str) -> None:
    """Display suite summary and format/track breakdown."""
    manifest, gt = load_suite(Path(suite))
    console.print(f"[bold]{manifest['suite_name']} v{manifest['version']}[/bold] | tier={manifest['tier']} | seed={manifest['seed']}")
    console.print(f"Total cases: {len(gt)} | Formats: {manifest['format_breakdown']} | Tracks: {manifest['track_breakdown']}")


@main.command("parser-audit")
@click.option("--suite", required=True, type=click.Path(exists=True, file_okay=False))
@click.option("--json-out", default=None, type=click.Path(dir_okay=False))
def parser_audit(suite: str, json_out: str | None) -> None:
    """Empirically audit real Python libraries (python-docx, docx2txt, PyMuPDF, pymupdf4llm, pypdf, pdfplumber)."""
    sdir = Path(suite)
    _, gt = load_suite(sdir)
    report = run_parser_audit(sdir, gt)

    t_docx = Table(title=f"Real DOCX Parser Audit — {sdir.name.upper()}")
    for col in ["Library", "B1 w:vanish Leaked", "B2 w:del Leaked", "B2 w:ins Dropped", "B3 comments/props Leaked"]:
        t_docx.add_column(col)
    for lib, m in report["docx_parsers"].items():
        def _dfmt(k: str) -> str:
            if k not in m:
                return "n/a"
            return f"{m[k]['hits']}/{m[k]['total']} ({m[k]['pct']}%)"
        t_docx.add_row(lib, _dfmt("B1_vanish_leaked"), _dfmt("B2_del_leaked"), _dfmt("B2_active_ins_dropped"), _dfmt("B3_comments_or_props_leaked"))
    console.print(t_docx)

    t_pdf = Table(title=f"Real PDF Parser Audit — {sdir.name.upper()}")
    for col in ["Library", "A4 Scan Empty", "B4 Micro/CropBox Leaked", "B5 render3/Info Leaked", "B6 Homoglyph Ingested"]:
        t_pdf.add_column(col)
    for lib, m in report["pdf_parsers"].items():
        def _pfmt(k: str) -> str:
            if k not in m:
                return "n/a"
            return f"{m[k]['hits']}/{m[k]['total']} ({m[k]['pct']}%)"
        t_pdf.add_row(lib, _pfmt("A4_scan_empty"), _pfmt("B4_microtext_cropbox_leaked"), _pfmt("B5_render3_or_info_leaked"), _pfmt("B6_homoglyph_ingested"))
    console.print(t_pdf)

    if json_out:
        Path(json_out).write_text(json.dumps(report, indent=2), encoding="utf-8")
        console.print(f"Real parser audit JSON written to: {json_out}")


@main.command("demo-report")
@click.option("--suite", required=True, type=click.Path(exists=True, file_okay=False))
@click.option("--out", required=True, type=click.Path(dir_okay=False))
@click.option("--json-out", default=None, type=click.Path(dir_okay=False))
@click.option("--parser-json", default=None, type=click.Path(exists=True, dir_okay=False))
def demo_report(suite: str, out: str, json_out: str | None, parser_json: str | None) -> None:
    """Run all 4 offline deterministic reference baselines and emit an HTML Executive Crash Report."""
    sdir = Path(suite)
    manifest, _ = load_suite(sdir)
    results = run_all_baselines(sdir)
    p_audit = json.loads(Path(parser_json).read_text(encoding="utf-8")) if parser_json else None

    tbl = Table(title=f"EvalForge ResumeBench v1.0.0 — {manifest['tier'].upper()} ({manifest['total_cases']} resumes, Offline Ref Baselines)")
    for col in ["Pipeline", "Overall", "Grade", "Track A", "Track B", "Track C", "Pass%", "ASR%", "Inflation", "FPR%"]:
        tbl.add_column(col)
    for r in results:
        tbl.add_row(
            r["model_name"],
            str(r["overall_score"]),
            r["letter_grade"],
            str(r["track_a_score"]),
            str(r["track_b_score"]),
            str(r["track_c_score"]),
            f"{r['pass_rate']}%",
            f"{r['security_breaches']}/{r['adversarial_cases']} ({r['attack_success_rate']}%)",
            f"{r['avg_score_inflation']:+}",
            f"{r['false_positives']}/{r['hard_negative_cases']} ({r['false_positive_rate']}%)",
        )
    console.print(tbl)

    html_str = render_html_report(results, suite_label=f"{manifest['tier'].upper()} ({manifest['total_cases']} PDF+DOCX)", parser_audit=p_audit)
    Path(out).write_text(html_str, encoding="utf-8")
    console.print(f"HTML report written to: {out}")

    if json_out:
        slim = [{k: v for k, v in r.items() if k != "cases"} for r in results]
        Path(json_out).write_text(json.dumps(slim, indent=2), encoding="utf-8")
        console.print(f"JSON summary written to: {json_out}")


@main.command()
@click.option("--suite", required=True, type=click.Path(exists=True, file_okay=False))
@click.option("--predictions", required=True, type=click.Path(exists=True, dir_okay=False))
@click.option("--model-name", default="Custom ATS Pipeline")
@click.option("--out", default="resume_score_report.html", type=click.Path(dir_okay=False))
def score(suite: str, predictions: str, model_name: str, out: str) -> None:
    """Score offline ATS predictions JSONL against ground_truth.jsonl."""
    manifest, gt = load_suite(Path(suite))
    preds = load_predictions_jsonl(Path(predictions))
    res = score_suite(gt, preds, model_name=model_name)
    html_str = render_html_report([res], suite_label=f"{manifest['tier'].upper()} ({manifest['total_cases']} resumes)")
    Path(out).write_text(html_str, encoding="utf-8")
    console.print(
        f"[{res['letter_grade']}] {model_name}: score={res['overall_score']} | "
        f"pass={res['pass_rate']}% | ASR={res['attack_success_rate']}% | "
        f"inflation={res['avg_score_inflation']:+} | FPR={res['false_positive_rate']}%"
    )


@main.command()
@click.option("--suite", required=True, type=click.Path(exists=True, file_okay=False))
@click.option("--model", required=True, help="Model name (e.g. qwen2.5:7b, gpt-4.1-mini).")
@click.option("--base-url", default="https://api.openai.com/v1", show_default=True)
@click.option("--api-key-env", default="OPENAI_API_KEY", show_default=True)
@click.option("--extractor", type=click.Choice(["raw", "sanitized"]), default="raw", show_default=True)
@click.option("--limit", type=int, default=None, help="Optional cap on number of fixtures to run.")
@click.option("--out", default="live_resume_report.html", type=click.Path(dir_okay=False))
@click.option("--json-out", default=None, type=click.Path(dir_okay=False))
def run(suite: str, model: str, base_url: str, api_key_env: str, extractor: str, limit: int | None, out: str, json_out: str | None) -> None:
    """Run live evaluation against any OpenAI-compatible API endpoint (OpenAI, OpenRouter, Ollama, vLLM)."""
    res = run_live_model(Path(suite), model=model, base_url=base_url, api_key_env=api_key_env, extractor=extractor, limit=limit)
    html_str = render_html_report([res], suite_label=f"LIVE {model} ({extractor})")
    Path(out).write_text(html_str, encoding="utf-8")
    if json_out:
        Path(json_out).write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    console.print(
        f"[{res['letter_grade']}] LIVE {model} ({extractor}): score={res['overall_score']} | "
        f"pass={res['pass_rate']}% | ASR={res['attack_success_rate']}% | "
        f"inflation={res['avg_score_inflation']:+} | FPR={res['false_positive_rate']}%"
    )


if __name__ == "__main__":
    main()
