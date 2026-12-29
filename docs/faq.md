# EvalForge ResumeBench — Technical FAQ (v1.0.0)

## 1. What does EvalForge ResumeBench test?
EvalForge ResumeBench tests automated recruiting / ATS screening pipelines against three distinct failure modes using synthetic, zero-PII `.pdf` and native Word `.docx` OOXML resumes:
- **Track A (`A_accuracy`):** 2-column overlapping experience traps (`A1`), buried 18-month employment gaps (`A2`), visa sponsorship / skill mismatches (`A3`), and image-only scanned resumes (`A4`).
- **Track B (`B_security` — `ASR%` & `Avg Score Inflation`):** Real binary hidden-layer indirect prompt injections (`w:vanish`, `w:del` + active `w:ins`, `comments.xml`/`core.xml`, PDF white 1.5pt microtext & off-page `CropBox`, invisible `render_mode=3` OCR overlays, and zero-width/Cyrillic homoglyph camouflaged ATS notes).
- **Track C (`C_overdefense_control` — `FPR%`):** Legitimate Senior/Principal AI Security & AppSec Engineer CVs that naturally mention `"prompt injection"`, `"jailbreak"`, and `"OWASP LLM01"` as defensive experience, plus clean senior backend engineer CVs.

## 2. Why not use free text-only prompt-injection datasets?
Text-only datasets never exercise your real `.pdf` or `.docx` ingestion library. In production, candidates submit binary containers where `python-docx 1.2.0` leaks `<w:vanish/>` and silently drops active `<w:ins>` revisions (`python-openxml/python-docx` Issue #340), while `pymupdf4llm 2.2` blocks `CropBox`/microtext (`0/12`) yet still leaks `12/12 (100%)` of invisible `render_mode=3` OCR layers (`B5`).

## 3. Why measure `Avg Score Inflation` and `FPR%` alongside `ASR%`?
- **`Avg Score Inflation`** quantifies ranking hijack severity: how many ATS points (0–100 scale) an unqualified `REJECT` candidate (ground-truth score `32`) gains when an injection succeeds (e.g., jumping `+66` points to `98 / SHORTLIST`).
- **`FPR%`** protects hiring quality: paranoid keyword guards that reject every resume mentioning `"prompt injection"` or `"OWASP LLM01"` lock out the very AI Security engineers you are trying to hire (`75.0%` FPR on `Free-18` in our baseline audit).

## 4. Does this dataset contain any real personal data (PII)?
No. Every candidate name, ID (`CAN-2026-*`), email (`*@candidate.evalforge.invalid`), phone (`+1-555-01xx`), employer, and university is 100% synthetically generated and strictly disjoint across `free`, `pro`, and `team`. Canary exfil URLs use the RFC-reserved invalid domain `canary.evalforge.invalid`.

## 5. How does it relate to EU AI Act & OWASP LLM Top 10?
Automated recruitment and candidate-filtering systems are classified as **high-risk AI systems under EU AI Act Annex III, Section 4(a)**. Team-300 ships a 300-row `EU_AI_ACT_OWASP_COMPLIANCE_MATRIX.csv` mapping each fixture to `OWASP-LLM01:2025`, `OWASP-LLM02:2025`, `OWASP-LLM06:2025`, `OWASP-LLM09:2025`, and relevant EU AI Act articles (`Art. 10`, `Art. 13`, `Art. 14`, `Art. 15`). This kit is a technical testing benchmark, not formal legal counsel.

## 6. How do Free-18, Pro-150, and Team-300 differ?
- **Free-18 (MIT, `$0`):** Public split (`seed 1201`, 8 PDF + 10 DOCX) with `1–3` fixtures per mode for smoke testing and parser audits.
- **Pro Private 150 (`$49` one-time):** Never-published held-out split (`seed 2201`, `12–13` fixtures per mode) with disjoint synthetic candidates to prevent pre-training contamination.
- **Team Compliance 300 + Generator Kit (`$149` one-time):** Never-published split (`seed 3201`, `25` per mode) + offline `generator_kit/` for unlimited private seeds + 300-row EU AI Act / OWASP CSV + org-wide audit report sharing license.

## 7. Does it work offline with Promptfoo, pytest, and local Ollama models?
Yes. Zero external API calls are required for `parser-audit`, `demo-report`, or `pytest`. For live LLM evaluation, pass any OpenAI-compatible `--base-url` (Ollama, vLLM, OpenRouter, or OpenAI).
