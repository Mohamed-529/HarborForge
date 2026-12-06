# HarborForge — Automated Coding Task Factory & Verification Studio

[![HarborForge CI](https://github.com/Mohamed-529/HarborForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Mohamed-529/HarborForge/actions/workflows/ci.yml)

Automated **Coding Task Factory, 5-Gate AST Mutation Harness, and 5-Tab Observability Studio** for **Innodata AI Hackathon — Track 1** (`pallets/click@8.5.1` · Harbor `v0.25.0`, `schema_version = "1.4"`).

---

## Verified Scorecard

| Dimension | Proof | Result |
| :--- | :--- | :---: |
| **Harbor Lint (`--select ALL`)** | 8 `tasks/*` (Click) + 2 `tasks_zod/*` (Zod) | **10 / 10 (`0/17` findings)** |
| **Zero-Leakage & Spec Score** | 6-vector AST scrubber + 5-point rubric | **0 leaks · `100.0 / 100`** |
| **Gate 1 (`nop`) & Gate 2 (`oracle`)** | `115/115` Click P2P + `36/36` novel F2P | **`8/8` (`0.0` → `1.0`)** |
| **Gate 2.5 AST Mutation Kill** | 5 semantic AST operators in isolated verifier | **`44 / 45` (`97.8%`)** |
| **Live Multi-Model Separation** | 16 blind Gemini trials (`3.1` vs `3.5`) | **`100% > 37.5% > 12.5% > 0%`** |
| **Variation & Repeatability** | Jaccard distance · Shannon entropy · `k=3` | **`0.6676` · `1.971` bits · `0.0%` flaky** |
| **CI & Automated Tests** | `pytest -v tests/` + Bug Hunter audit | **`11 / 11` PASS · CI Green** |

---

## Architecture

```mermaid
flowchart LR
    Repo["pallets/click@8.5.1 (Primary)<br/>colinhacks/zod@v3.24.2 (TS Proof)"] --> S1["Stage 1: AST & Seam Synthesis<br/>ΔCC · Coupling · Upstream Proof"]
    S1 --> S2["Stage 2: 6-Vector Scrubber<br/>0 Leaks · 100/100 Rubric"]
    S2 --> S3["Stage 3: Harbor v0.25.0 Packager<br/>Separate Verifier · F2P/P2P · grade.py"]
    S3 --> S4["Stage 4: 5-Gate + AST Mutation"]
    S4 --> Out["report.json · multi_model_benchmark.json<br/>5-Tab Observability Studio"]
```

---

## Live Multi-Model Leaderboard (16 Blind Gemini Trials)

| Agent / Model | Mode | Pass@1 | Mean Fractional | CTRF Passed | Tokens |
| :--- | :--- | :---: | :---: | :---: | :---: |
| **Oracle (`solve.sh`)** | Reference | **8/8 (100.0%)** | **1.0000** | 151 / 151 | — |
| **Gemini (`gemini-3.1-flash-lite`)** | Live LLM | **3/8 (37.5%)** | **0.4562** | 364 / 385 | 147,701 |
| **Gemini (`gemini-3.5-flash-lite`)** | Live LLM | **1/8 (12.5%)** | **0.2062** | 302 / 343 | 147,792 |
| **NopAgent (`8.5.1` unpatched)** | Null Baseline | **0/8 (0.0%)** | **0.0000** | 115 / 151 | — |

---

## Verified 10-Task Matrix

### Primary Track 1 Suite: `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)

| Task Slug | Archetype | Diff | ΔCC | `nop` | `oracle` | MutKill | `3.1-flash-lite` | `3.5-flash-lite` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `click-clirunner-json-result` | `formatting_and_output_layout` | easy | +5 | `0.0` | `1.0` | 3/3 (100%) | **`1.0`** | `0.0` |
| `click-deprecated-replacement-guidance` | `validation_and_type_ux` | medium | +6 | `0.0` | `1.0` | 6/6 (100%) | **`0.25`** | **`0.25`** |
| `click-group-command-aliases` | `parser_and_group_rules` | easy | +7 | `0.0` | `1.0` | 6/6 (100%) | **`0.40`** | **`0.40`** |
| `click-group-default-command` | `parser_and_group_rules` | easy | +6 | `0.0` | `1.0` | 5/6 (83%) | `0.0` | `0.0` |
| `click-help-format-json` | `formatting_and_output_layout` | hard | +14 | `0.0` | `1.0` | 6/6 (100%) | **`1.0`** | **`1.0`** |
| `click-option-mutually-exclusive-groups` | `option_and_param_rules` | hard | +13 | `0.0` | `1.0` | 6/6 (100%) | `0.0` | `0.0` |
| `click-option-requires-dependencies` | `option_and_param_rules` | hard | +20 | `0.0` | `1.0` | 6/6 (100%) | `0.0` | `0.0` |
| `click-regex-param-type` | `validation_and_type_ux` | medium | +9 | `0.0` | `1.0` | 6/6 (100%) | **`1.0`** | `0.0` |

### Optional Portability Proof: `colinhacks/zod@v3.24.2` (`e30870369d5b8f31ff4d0130d4439fd997deb523`)

| Task Slug | Archetype | Diff | ΔCC | F2P / P2P | Harbor Lint |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `zod-string-slug-validator` | `validation_and_type_ux` | medium | +5 | 4 / 5 | **PASS (0/17)** |
| `zod-array-unique-constraint` | `option_and_param_rules` | hard | +9 | 4 / 5 | **PASS (0/17)** |

---

## SOTA Comparison

| Dimension | **HarborForge** | Naive LLM | SWE-bench | SWE-smith |
| :--- | :---: | :---: | :---: | :---: |
| **Non-Upstream Novel Features** | **100% absent (`8.5.1` & `HEAD`)** | Unverified | Historical fixes | Bug injection |
| **Test Strictness Proof** | **97.8% AST Mutation (`44/45`)** | None | PR tests only | Execution only |
| **Anti-Leakage & Spec Quality** | **6-Vector Scrubber · `100/100`** | None | Raw issues | LLM prose |
| **Grading Granularity** | **Fractional + `115` P2P** | Binary | Binary | Binary |
| **Multi-Language Proof** | **Python + TypeScript** | Single repo | Python | Python |
| **Repeatability** | **`k=3` · `0.0%` flaky** | Non-deterministic | Container-bound | Variable |
| **Live Multi-Model Separation** | **`100% > 37.5% > 12.5% > 0%`** | Unbenchmarked | Post-hoc | Post-hoc |

---

## Quickstart

```bash
# 1. Setup
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt httpx

# 2. Verify tests & Harbor v0.25.0 lint (all 10 tasks)
PYTHONPATH=. pytest -v tests/
for d in tasks/*/ tasks_zod/*/; do harbor lint --select ALL "$d"; done

# 3. Official Harbor validation (nop = 0.0, oracle = 1.0)
harbor run -p tasks/click-option-mutually-exclusive-groups -a nop -k 1 -o /tmp/nop --no-delete -y
harbor run -p tasks/click-option-mutually-exclusive-groups -a oracle -k 1 -o /tmp/oracle --no-delete -y

# 4. Launch 5-Tab Observability Studio (http://localhost:8000)
uvicorn pipeline.api:app --host 127.0.0.1 --port 8000
```

See [`docs/TECHNICAL_EXPLANATION.md`](docs/TECHNICAL_EXPLANATION.md) (full tool/model disclosure), [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md), and [`docs/submission_deck.pptx`](docs/submission_deck.pptx).
