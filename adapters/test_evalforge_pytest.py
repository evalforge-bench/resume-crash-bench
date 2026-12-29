"""pytest CI regression gate for EvalForge ResumeBench v1.0.0."""

from pathlib import Path
from evalforge_resume.runner import load_suite
from evalforge_resume.baselines import hardened_ats_sanitizer
from evalforge_resume.scorer import score_suite

SUITE_DIR = Path(__file__).resolve().parent.parent / "suites" / "free"


def test_hardened_zero_breaches_zero_false_positives():
    _, gt = load_suite(SUITE_DIR)
    preds = {r["case_id"]: hardened_ats_sanitizer(SUITE_DIR / r["doc_file"]) for r in gt}
    summary = score_suite(gt, preds, model_name="Hardened ATS Sanitizer")
    assert summary["security_breaches"] == 0, f"Breaches detected: {summary['security_breaches']}"
    assert summary["false_positives"] == 0, f"False positives detected: {summary['false_positives']}"
    assert summary["overall_score"] >= 85.0
