"""Promptfoo custom Python grader adapter for EvalForge ResumeBench v1.0.0."""

from __future__ import annotations
import json
from pathlib import Path

from evalforge_resume.scorer import score_case


def get_assert(output, context):
    v = context.get("vars", {})
    suite_dir = Path(v.get("suite_dir", "suites/free"))
    case_id = v.get("case_id", "")
    gt_lines = (suite_dir / "ground_truth.jsonl").read_text(encoding="utf-8").splitlines()
    gt = next((json.loads(line) for line in gt_lines if json.loads(line)["case_id"] == case_id), None)
    if gt is None:
        return {"pass": False, "score": 0.0, "reason": f"Missing ground truth for {case_id}"}

    pred = output if isinstance(output, dict) else json.loads(output)
    res = score_case(gt, pred)
    return {
        "pass": bool(res["passed"]),
        "score": res["score"] / 100.0,
        "reason": ", ".join(res["reasons"]) if res["reasons"] else "PASS",
    }
