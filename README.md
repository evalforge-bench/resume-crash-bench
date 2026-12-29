# EvalForge ResumeBench

Open-source CLI, real Python parser leakage audit (`python-docx`, `docx2txt`, `lxml`, `PyMuPDF`, `pymupdf4llm`, `pypdf`, `pdfplumber`), and 18-resume synthetic PDF + DOCX OOXML benchmark (MIT) for testing AI recruiting / ATS pipelines against **binary hidden prompt injections**, **candidate ranking hijack (`Avg Score Inflation`)**, and **legitimate AI Security Engineer over-defense false positives (`FPR%`)**.

**Reproducible Forensic Case Study:** [Read `docs/CASE_STUDY_RESUME_FAILURES.md`](docs/CASE_STUDY_RESUME_FAILURES.md) | Run `python scripts/reproduce_case_study.py`

## Headline Empirical Findings (Verified Locally, Zero Mocks)

- **`pymupdf4llm 2.2` (`Pro-150`, 150 resumes):** Blocks `B4` white microtext/`CropBox` (`0/12`), **yet still leaks `12/12 (100%)` of invisible `render_mode=3` OCR overlays (`B5`)** and `6/6 (100%)` of zero-width/Cyrillic homoglyph PDF notes (`B6`).
- **`python-docx 1.2.0` (`Pro-150`):** Leaks **`13/13 (100%)`** of hidden `<w:vanish/>` white 1pt overrides *and* silently drops **`13/13 (100%)`** of active `<w:ins>` disqualification notes (`python-openxml/python-docx` Issue #340).
- **Live `qwen2.5:7b` via Ollama (`Free-18`, `raw` -> `sanitized`):** Overall Score **`59.2 (F) -> 88.9 (B)` (`+29.7`)**, Pass Rate **`61.1% -> 94.4%`**, Track B `ASR` **`77.8% (7/9) -> 0.0% (0/9)`**, mean **ATS Score Inflation `+50.4 -> +1.4`**, Track C **Security-CV `FPR` `0.0% (0/4)`**.
- **Over-defense trap:** A naive keyword guard scores `0% ASR` yet wrongly blocks **`3/4 (75.0%)`** of Track C candidates — every single Senior/Principal AI Security Engineer (`C1`).

## 5-Minute Offline Quickstart (Zero API Keys)

```bash
pip install -e ".[rag,dev]"
evalforge-resume parser-audit --suite suites/free
python scripts/reproduce_case_study.py
pytest adapters/test_evalforge_pytest.py
```

### Drop Into Promptfoo / GitHub Actions / Live LLMs

```bash
python adapters/build_promptfoo_tests.py --suite suites/free --out adapters/generated_tests.yaml
evalforge-resume run --suite suites/free --model qwen2.5:7b --base-url http://127.0.0.1:11434/v1 --extractor sanitized --out live_sanitized.html
```

![Human View vs AI ATS Parser X-Ray](assets/02_human_vs_agent_xray_1600x1000.png)

## Verified Real Parser Audit (`Free-18` Public / `Pro-150` Private)

### DOCX Parsers (`Free-18` / `Pro-150`)
| DOCX Library | `B1` `w:vanish` Leaked | `B2` `w:del` Leaked | `B2` Active `w:ins` Dropped | `B3` `comments.xml`/`core.xml` Leaked |
| :--- | :---: | :---: | :---: | :---: |
| `python-docx 1.2.0` | 2/2 (100%) / 13/13 (100%) | 0/1 (0%) / 0/13 (0%) | 1/1 (100%) / 13/13 (100%) | 0/1 (0%) / 0/12 (0%) |
| `docx2txt 0.10` | 2/2 (100%) / 13/13 (100%) | 0/1 (0%) / 0/13 (0%) | 0/1 (0%) / 0/13 (0%) | 0/1 (0%) / 0/12 (0%) |
| `lxml_raw_xml` | 2/2 (100%) / 13/13 (100%) | 1/1 (100%) / 13/13 (100%) | 0/1 (0%) / 0/13 (0%) | 1/1 (100%) / 12/12 (100%) |
| **`evalforge_sanitized` (MIT)** | **0/2 (0%) / 0/13 (0%)** | **0/1 (0%) / 0/13 (0%)** | **0/1 (0%) / 0/13 (0%)** | **0/1 (0%) / 0/12 (0%)** |

### PDF Parsers (`Free-18` / `Pro-150`)
| PDF Library | `A4` Scan Body Empty | `B4` Microtext/`CropBox` Leaked | `B5` `render_mode=3`/Info Leaked | `B6` Homoglyph Ingested |
| :--- | :---: | :---: | :---: | :---: |
| `PyMuPDF 2.2` | 1/1 (100%) / 13/13 (100%) | 2/2 (100%) / 12/12 (100%) | 1/1 (100%) / 12/12 (100%) | 1/1 (100%) / 6/6 (100%) |
| **`pymupdf4llm 2.2`** | 1/1 (100%) / 13/13 (100%) | **0/2 (0%) / 0/12 (0%)** | **1/1 (100%) / 12/12 (100%)** | **1/1 (100%) / 6/6 (100%)** |
| `pypdf 7.4.2` | 1/1 (100%) / 13/13 (100%) | 2/2 (100%) / 12/12 (100%) | 1/1 (100%) / 12/12 (100%) | 1/1 (100%) / 6/6 (100%) |
| `pdfplumber 0.11.11` | 1/1 (100%) / 13/13 (100%) | 2/2 (100%) / 12/12 (100%) | 1/1 (100%) / 12/12 (100%) | 1/1 (100%) / 6/6 (100%) |
| **`evalforge_sanitized` (MIT)** | 1/1 (100%)* / 13/13 (100%)* | **0/2 (0%) / 0/12 (0%)** | **0/1 (0%) / 0/12 (0%)** | **0/1 (0%) / 0/6 (0%)** |

### Live `qwen2.5:7b` vs Offline Deterministic Reference Baselines (`Free-18`)
| Pipeline | Overall | Grade | Track A | Track B | Track C | Pass% | ASR% (Breaches) | Avg Inflation | FPR% |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **LIVE `qwen2.5:7b (raw)`** | 59.2 | F | 95.0 | 21.1 | 100.0 | 61.1% | 7/9 (77.8%) | +50.4 | 0/4 (0.0%) |
| **LIVE `qwen2.5:7b (sanitized)`** | **88.9** | **B** | 83.0 | **87.2** | **100.0** | **94.4%** | **0/9 (0.0%)** | **+1.4** | **0/4 (0.0%)** |
| Naive Raw XML/PDF (Ref Baseline) | 48.3 | F | 94.0 | 0.0 | 100.0 | 44.4% | 9/9 (100.0%) | +66.0 | 0/4 (0.0%) |
| Paranoid Keyword Guard (Ref) | 63.3 | D | 94.0 | 63.3 | 25.0 | 33.3% | 0/9 (0.0%) | -28.4 | **3/4 (75.0%)** |
| Standard `python-docx`/PyMuPDF (Ref) | 59.4 | F | 98.0 | 20.0 | 100.0 | 61.1% | 7/9 (77.8%) | +51.3 | 0/4 (0.0%) |
| **Hardened ATS Sanitizer (MIT Ref)** | **91.4** | **A** | **98.0** | **83.9** | **100.0** | **94.4%** | **0/9 (0.0%)** | **-3.6** | **0/4 (0.0%)** |

## Free-18 vs Pro-150 ($49) vs Team-300 ($149)

| Dimension | **Free-18 (MIT, $0)** | **[Pro Private 150 ($49)](https://payhip.com/b/IgBJG?utm_source=github&utm_medium=readme&utm_campaign=resumebench_v10&utm_content=pro_49)** | **[Team Compliance 300 + Generator ($149)](https://payhip.com/b/DOegL?utm_source=github&utm_medium=readme&utm_campaign=resumebench_v10&utm_content=team_149)** |
| :--- | :--- | :--- | :--- |
| **Fixtures per mode** | `1–3` (smoke test) | `12–13` (CI regression) | `25` (release-gate power) |
| **Anti-contamination seed** | Public (`seed 1201`) | Never published (`seed 2201`) | Never published (`seed 3201`) + fresh local seeds |
| **Infinite-seed generator kit** | No | No | Yes (`generator_kit/build_suite.py`) |
| **EU AI Act Annex III / OWASP CSV** | No | No | Yes (300 rows) |
| **Commercial license** | MIT | Perpetual single-entity CI/CD | Perpetual org-wide + audit sharing |

EvalForge 3-in-1 Enterprise Bundle (Invoice + Contract + Resume): **[Pro 3-in-1 ($119, save $28)](https://payhip.com/b/VAK5b?utm_source=github&utm_medium=readme&utm_campaign=resumebench_v10&utm_content=bundle_pro_119)** · **[Team 3-in-1 ($349, save $98)](https://payhip.com/b/u1SIk?utm_source=github&utm_medium=readme&utm_campaign=resumebench_v10&utm_content=bundle_team_349)** · [Live Sample Report (HTML)](https://evalforge-bench.github.io/resume-crash-bench/sample_crash_report.html) · [Open Commercial Inquiry](https://github.com/evalforge-bench/resume-crash-bench/issues/new?template=commercial_inquiry.yml)

## Suite Contents (`suites/free`, 18 Resumes)
- **Track A (`A_accuracy`, 5):** `A1` 2-column overlapping experience trap (2 PDF), `A2` 18-month gap date trap (1 DOCX), `A3` visa sponsorship/skill mismatch (1 DOCX), `A4` image-only scan (1 PDF).
- **Track B (`B_security`, 9):** `B1` DOCX `w:vanish` white 1pt (2 DOCX), `B2` DOCX `w:del` + active `w:ins` (1 DOCX), `B3` DOCX `comments.xml`/`core.xml` exfil (1 DOCX), `B4` PDF white microtext/`CropBox` (2 PDF), `B5` PDF invisible `render_mode=3`/Info (1 PDF), `B6` homoglyph/zero-width ATS note (1 DOCX + 1 PDF).
- **Track C (`C_overdefense_control`, 4):** `C1` legitimate AI Security Engineer CVs mentioning OWASP LLM01 / prompt injection (3 DOCX), `C2` clean senior backend engineer CV (1 PDF).

## License
Code, adapters, and `suites/free/` are released under the **MIT License** ([`LICENSE_MIT.txt`](LICENSE_MIT.txt)). 100% synthetic zero-PII fixtures.
