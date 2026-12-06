# HarborForge — Automated Coding Task Factory & Multi-Model Verification Studio

[![HarborForge CI](https://github.com/Mohamed-529/HarborForge/actions/workflows/ci.yml/badge.svg)](https://github.com/Mohamed-529/HarborForge/actions/workflows/ci.yml)

**HarborForge** is a production-grade, reusable **Coding Task Factory, 5-Gate AST Mutation Verification Harness, and Interactive Observability Studio** built for **Innodata AI Hackathon — Challenge 01 (Coding Task Factory)** and strictly compliant with **Harbor `v0.25.0`** (`schema_version = "1.4"`).

Given an existing software repository, HarborForge analyzes its AST, synthesizes **brand-new, non-upstream feature-development tasks** (zero bug fixes, zero upstream commit leakage), scrubs specifications across 6 leakage vectors, packages isolated Harbor containers with exact SWE-bench fractional grading, proves verifier test strength via **AST mutation testing**, and benchmarks live AI coding models with automated failure taxonomy classification.

---

## Executive Scorecard (Verified End-to-End)

| Evaluation Dimension | HarborForge Evidence | Verified Result |
| :--- | :--- | :---: |
| **Harbor v0.25.0 Compliance** | `harbor lint --select ALL` across all 10 packaged tasks (8 Click + 2 Zod) | **10 / 10 PASS (`0/17` findings)** |
| **Zero-Leakage & Spec Quality** | 6-vector AST/regex anti-leakage scrubber + 5-dimension completeness rubric | **0 leaks · `100.0 / 100` mean** |
| **Fail-to-Pass & Oracle Gates** | Gate 1 (`nop` = `0.0`, 115/115 P2P pass) · Gate 2 (`oracle` = `1.0`, 151/151 pass) | **8 / 8 PASS (`100%`)** |
| **Verifier Strength (Gate 2.5)** | Python AST semantic mutation testing inside isolated verifier containers | **`44 / 45` mutants killed (`97.8%`)** |
| **Live Multi-Model Discrimination** | 16 live Gemini trials (`gemini-3.1-flash-lite` vs `gemini-3.5-flash-lite`) | **`100% > 37.5% > 12.5% > 0%`** |
| **Multi-Repo & Language Generalization** | Primary Python suite (`pallets/click@8.5.1`) + 2nd official TS repo (`colinhacks/zod@v3.24.2`) | **2 repos · 2 languages · 10 tasks** |
| **Meaningful Variation & Repeatability** | Pairwise Jaccard distance · Shannon archetype entropy · `k=3` SHA-256 determinism | **`0.6676` dist · `1.971` bits · `0.0%` flaky** |
| **Automated Test & Security Hardening** | `pytest -v tests/` + Bug Hunter adversarial audit (`4/4` findings resolved) | **11 / 11 PASS · `0` secrets** |

---

## Why HarborForge Stands Apart

1. **100% Novel, Non-Upstream Feature Tasks (Zero Memorized Bug Fixes)**
   Every task starts from a single pinned, verified release commit (`pallets/click@8.5.1`, SHA `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) and passes an automated **Upstream Non-Existence Proof** confirming its defining symbols exist in neither tag `8.5.1` nor `HEAD` (`8/8` verified absent).
2. **Exact SWE-bench Fractional Grading with Regression Gating**
   Each task bundles `tests/fail_to_pass.json` (`36` novel feature tests), `tests/pass_to_pass.json` (`115` AST-discovered Click `8.5.1` regression tests), and offline `tests/grade.py`:
   - `0.0` if **any** existing `pass_to_pass` regression test fails.
   - `1.0` if all `pass_to_pass` and all `fail_to_pass` tests pass.
   - `passed_f2p / total_f2p` (exact fractional credit) otherwise.
3. **Gate 2.5 — AST Mutation Testing Proof (`97.8%` Kill Rate)**
   To prove our verifier suites cannot be gamed by trivial or broken patches, Gate 2.5 injects semantic AST mutations (`cond_negate`, `cmp_flip`, `return_none`, `bool_const_flip`, `bool_op_swap`) directly into oracle-modified lines inside the verifier container and confirms pytest kills **`44 / 45` mutants (`97.8%`)**.
4. **Live Multi-Model Evaluation (Zero Hardcoded Baseline Cheats)**
   `pipeline/baseline_agent.py` and `scripts/run_live_multimodel_eval.py` evaluate real Gemini models via `GEMINI_API_KEY` with structured edits, token/latency telemetry, and automated 4-class failure taxonomy. When no API key is present, the pipeline records explicit `evaluation_mode: "offline_no_api_key"` telemetry rather than fabricating scores.
5. **Repo-Agnostic Dynamic Factory + `colinhacks/zod@v3.24.2` Proof**
   `pipeline/dynamic_synthesizer.py` inspects both **Python** and **TypeScript** codebases for public extension seams and supports live LLM synthesis with automated leakage scrubbing (`POST /api/forge` verified live on `colinhacks/zod` → `zod-branded-structural-guard`, spec `85.0/100`, `0` leaks). It also ships **2 verified Harbor v0.25.0 TypeScript tasks** for official hackathon repository `colinhacks/zod@v3.24.2` (`tasks_zod/`).
6. **Interactive 5-Tab Observability Studio**
   FastAPI web studio (`dashboard/`) providing a live Verification Matrix, Side-by-Side Diff & Mutant Inspector, SVG AST Call-Graph Viewer, Multi-Model Benchmark & Failure Taxonomy Analytics, and a **Live Repo-Agnostic Task Forge + Diversity & Repeatability** tab.

---

## System Architecture

```mermaid
flowchart LR
    Repo["Target Codebase<br/>pallets/click@8.5.1 (Python)<br/>colinhacks/zod@v3.24.2 (TS)"] --> S1["Stage 1: AST & Seam Analyzer<br/>ΔCC · Cross-File Coupling · Upstream Proof"]
    S1 --> S2["Stage 2: 6-Vector Zero-Leakage Scrubber<br/>+ 0-100 Spec Completeness Scorer"]
    S2 --> S3["Stage 3: Harbor v0.25.0 Packager<br/>Separate Verifier · F2P/P2P · grade.py"]
    S3 --> S4["Stage 4: 5-Gate + AST Mutation Harness"]

    S4 --> G0["Gate 0: harbor lint ALL (10/10 · 0/17)<br/>+ Zero-Leakage + Upstream Absent"]
    S4 --> G1["Gate 1: nop = 0.0<br/>115/115 P2P pass · 0/36 F2P"]
    S4 --> G2["Gate 2: oracle = 1.0<br/>151/151 total checks pass"]
    S4 --> G25["Gate 2.5: AST Mutation Kill<br/>44/45 mutants killed (97.8%)"]
    S4 --> G3["Gate 3: Live Multi-Model Gemini<br/>3.1-flash-lite 37.5% · 3.5-flash-lite 12.5%"]

    G0 & G1 & G2 & G25 & G3 --> Out["report.json · multi_model_benchmark.json<br/>diversity_repeatability.json · 5-Tab Studio"]
```

---

## Live Multi-Model Benchmark Results (Gate 3)

Executed live across **16 real Gemini trials** on all 8 `pallets/click@8.5.1` tasks (recorded in [`results/multi_model_benchmark.json`](results/multi_model_benchmark.json) and [`results/report.json`](results/report.json)):

| Agent / Model | Mode | Pass@1 | Mean Fractional Reward | CTRF Checks Passed | Total Tokens | Key Observed Outcomes |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| **Oracle (`solve.sh`)** | Reference | **8/8 (100.0%)** | **1.0000** | 151 / 151 | — | All F2P + P2P pass |
| **GeminiCodingAgent (`gemini-3.1-flash-lite`)** | Live LLM | **3/8 (37.5%)** | **0.4562** | 364 / 385 | 147,701 | 3 Solved (`1.0`), 2 Partial Fixes (`0.40`, `0.25`), 2 Contract Mismatches |
| **GeminiCodingAgent (`gemini-3.5-flash-lite`)** | Live LLM | **1/8 (12.5%)** | **0.2062** | 302 / 343 | 147,792 | 1 Solved (`1.0`), 2 Partial Fixes (`0.40`, `0.25`), 1 Regression Gate Trigger (`0.0`) |
| **NopAgent (`8.5.1` unpatched)** | Null Baseline | **0/8 (0.0%)** | **0.0000** | 115 / 151 | — | 100% P2P pass, 0% F2P pass |

This demonstrates clear model discrimination (`100% > 37.5% > 12.5% > 0%`), active fractional credit (`0.25`, `0.40`), and real regression-gate protection when a model breaks existing Click `pass_to_pass` behavior.

---

## Blind Spec-Only Solvability Proof & SOTA Benchmark Comparison

### Blind Spec-Only Solvability Proof
In our live Gate 3 trials, both `gemini-3.1-flash-lite` and `gemini-3.5-flash-lite` operated **strictly blind** — receiving **only** `instruction.md` and the unpatched `/app/src/click` files, with zero access to `/tests`, `solution/solve.sh`, or git history. Under these blind conditions, `gemini-3.1-flash-lite` solved **3 / 8 tasks to exact `1.0`** (`click-clirunner-json-result`, `click-help-format-json`, `click-regex-param-type`) and achieved **non-zero fractional credit** on 2 additional tasks (`0.40` on `click-group-command-aliases`, `0.25` on `click-deprecated-replacement-guidance`) while preserving 100% of `pass_to_pass` regression tests — proving empirically that the zero-leakage specifications are unambiguous and independently solvable without hidden test knowledge.

### SOTA Benchmark Comparison

| Capability Dimension | **HarborForge (Ours)** | Naive LLM Task Generators | SWE-bench (Commit Replay) | SWE-smith |
| :--- | :---: | :---: | :---: | :---: |
| **(a) Non-Upstream Novel Features** | **100% novel** (verified absent in `8.5.1` & `HEAD`) | Unverified / often trivial or broken | Historical upstream bug fixes (memorization risk) | Synthetic bug injection on existing code |
| **(b) Test Strictness Verification** | **97.8% AST Mutation Kill Rate** (`44/45` mutants killed) | None (happy-path only) | Manual / PR-author tests only | Execution pass/fail only (no mutation proof) |
| **(c) Anti-Leakage Enforcement** | **6-Vector AST Scrubber** + `100/100` Spec Completeness | None (often leaks hints/tests) | GitHub issue prose (variable quality) | LLM-generated issue text |
| **(d) Grading Granularity** | **SWE-bench Fractional Reward** + `115` P2P Regressions | Binary pass/fail | Binary resolved / unresolved | Binary pass/fail |
| **(e) Multi-Language / Multi-Repo Proof** | **Python (`pallets/click`) + TypeScript (`colinhacks/zod`)** | Single toy repo | Python-centric (original) | Python-focused |
| **(f) Repeatability & Determinism** | **`k=3` SHA-256 deterministic** (`0.0%` flakiness) | Non-deterministic prompt output | Container-dependent | Variable synthetic stability |
| **(g) Live Multi-Model Separation** | **Oracle `100%` > `3.1-flash-lite` `37.5%` > `3.5-flash-lite` `12.5%` > Nop `0%`** | Unbenchmarked | Evaluated post-hoc | Evaluated post-hoc |

---

## Verified 10-Task Multi-Repository Matrix

### Primary Suite: `pallets/click@8.5.1` (Python — 8 / 8 Fully Verified)

Balanced across **4 orthogonal behavioral archetypes** (`2` per archetype) and **3 AST-calibrated difficulty tiers** (`3 Easy · 2 Medium · 3 Hard`):

| Task Slug | Archetype | Diff | ΔCC | Coupling | Spec | Gate 1 `nop` | Gate 2 `oracle` | Gate 2.5 MutKill | `gemini-3.1-flash-lite` | `gemini-3.5-flash-lite` |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `click-clirunner-json-result` | `formatting_and_output_layout` | easy | +5 | 0.2 | 100/100 | `0.0` (10/10·0/4) | `1.0` (10/10·4/4) | 3/3 (**100%**) | **`1.0`** (Solved) | `0.0` (Syntax/Patch) |
| `click-deprecated-replacement-guidance` | `validation_and_type_ux` | medium | +6 | 17.2 | 100/100 | `0.0` (15/15·0/4) | `1.0` (15/15·4/4) | 6/6 (**100%**) | **`0.25`** (Partial Fix) | **`0.25`** (Partial Fix) |
| `click-group-command-aliases` | `parser_and_group_rules` | easy | +7 | 17.2 | 100/100 | `0.0` (15/15·0/5) | `1.0` (15/15·5/5) | 6/6 (**100%**) | **`0.40`** (Partial Fix) | **`0.40`** (Partial Fix) |
| `click-group-default-command` | `parser_and_group_rules` | easy | +6 | 17.2 | 100/100 | `0.0` (15/15·0/5) | `1.0` (15/15·5/5) | 5/6 (**83%**) | `0.0` (Syntax/Patch) | `0.0` (Syntax/Patch) |
| `click-help-format-json` | `formatting_and_output_layout` | hard | +14 | 20.0 | 100/100 | `0.0` (15/15·0/4) | `1.0` (15/15·4/4) | 6/6 (**100%**) | **`1.0`** (Solved) | **`1.0`** (Solved) |
| `click-option-mutually-exclusive-groups` | `option_and_param_rules` | hard | +13 | 20.8 | 100/100 | `0.0` (15/15·0/5) | `1.0` (15/15·5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) | `0.0` (Syntax/Patch) |
| `click-option-requires-dependencies` | `option_and_param_rules` | hard | +20 | 20.8 | 100/100 | `0.0` (15/15·0/5) | `1.0` (15/15·5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) | `0.0` (Syntax/Patch) |
| `click-regex-param-type` | `validation_and_type_ux` | medium | +9 | 20.8 | 100/100 | `0.0` (15/15·0/4) | `1.0` (15/15·4/4) | 6/6 (**100%**) | **`1.0`** (Solved) | `0.0` (Regression) |

### Second Official Codebase Proof: `colinhacks/zod@v3.24.2` (TypeScript — 2 / 2 Harbor Lint Clean)

Packaged under `tasks_zod/` at pinned commit `e30870369d5b8f31ff4d0130d4439fd997deb523` with Node 20 SHA-256 pinned Dockerfiles, isolated verifiers, Vitest `fail_to_pass` / `pass_to_pass` grading, and `0/17` `harbor lint --select ALL` findings:

| Task Slug | Archetype | Diff | ΔCC | Spec | F2P / P2P | Harbor Lint (`--select ALL`) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| `zod-string-slug-validator` | `validation_and_type_ux` | medium | +5 | 100/100 | 4 / 5 | **PASS (0 findings)** |
| `zod-array-unique-constraint` | `option_and_param_rules` | hard | +9 | 100/100 | 4 / 5 | **PASS (0 findings)** |

---

## Quantitative Variation, Repeatability & Security Hardening

- **Pairwise Diversity Matrix ([`results/diversity_repeatability.json`](results/diversity_repeatability.json)):**
  - **10 tasks** across **2 repositories** (`pallets/click`, `colinhacks/zod`) and **2 languages** (`Python`, `TypeScript`).
  - **Mean Pairwise Jaccard Distance:** **`0.6676`** · **Shannon Archetype Entropy:** **`1.971 bits`**.
- **Repeatability & Zero-Flakiness Audit (`k=3`):**
  - **`10/10` bundle SHA-256 hashes identical across repeated passes** (`all_bundle_hashes_deterministic: true`).
  - **`0.0%` flakiness rate** · **`0.0000`** Gate 1 & Gate 2 reward variance.
- **Bug Hunter Adversarial Security & Reliability Audit:**
  - Audited `pipeline/` with `codexstar69/bug-hunter` deterministic triage (`triage.cjs`) + Hunter/Skeptic/Referee review.
  - Resolved all 4 confirmed findings: updated default Gemini models to live-verified endpoints with 429/503 retry backoff, added live LLM spec leakage scrubbing (`_audit_and_scrub_dynamic_spec`), hardened shell escaping with `shlex.quote`, and enforced `http(s)://` URL validation on `POST /api/forge` (HTTP 400 regression test included).

---

## Repository Layout

```text
HarborForge/
├── Makefile                           # 1-command workflows: make demo, make dashboard, make lint, make test, make deck
├── generate.py                        # End-to-end 4-stage CLI orchestrator (--eval-models, --zod-proof, --repeat-k)
├── pyproject.toml & requirements.txt  # Pinned Harbor v0.25.0 & tooling dependencies
├── dashboard/                         # 5-Tab Interactive Observability Studio (FastAPI on :8000)
│   ├── index.html                     # Matrix, Diff/Mutant Inspector, SVG AST Graph, Analytics, Live Forge & Diversity
│   ├── styles.css                     # Editorial Light/Dark CSS design system
│   └── app.js                         # FastAPI client, diff highlighter, SVG call-graph renderer & Live Forge UI
├── pipeline/
│   ├── config.py                      # Pinned Click 8.5.1 & Zod v3.24.2 SHAs, Harbor v0.25.0 & live Gemini defaults
│   ├── feature_synthesizer.py         # AST-guided novel feature synthesizer + Upstream Non-Existence Proof (Click)
│   ├── dynamic_synthesizer.py         # Repo-agnostic Python/TypeScript seam scanner, live LLM forge & Zod proof
│   ├── diversity_repeatability.py     # Pairwise Jaccard diversity matrix, Shannon entropy & k=3 determinism audit
│   ├── stage1_miner.py                # Stage 1: AST diff, McCabe ΔCC, cross-file coupling & call-graph exporter
│   ├── stage2_spec_generator.py       # Stage 2: 6-vector anti-leakage scrubber + 0-100 spec completeness scorer
│   ├── stage3_packager.py             # Stage 3: Strict Harbor v0.25.0 packager + SWE-bench fractional grade.py
│   ├── stage4_verifier.py             # Stage 4: 5-gate Docker harness, multi-model Gate 3 & leaderboard exporter
│   ├── mutation_tester.py             # Gate 2.5: Python AST semantic mutation testing engine (97.8% kill rate)
│   ├── failure_taxonomy.py            # Automated 4-class agent failure classifier (P2P + F2P CTRF aware)
│   ├── baseline_agent.py              # Harbor v0.25.0 multi-model Gemini BaseAgent + honest offline telemetry
│   └── api.py                         # FastAPI Studio server (`/api/overview`, `/api/models`, `/api/diversity`, `/api/forge`)
├── scripts/
│   ├── run_live_multimodel_eval.py    # Live multi-model Gemini Gate 3 evaluator (structured search/replace + SWE-bench grading)
│   ├── build_submission_deck.py       # Generates official 11-slide Innodata PPTX deck from live report.json
│   └── build_static_artifacts.py      # Builds portable standalone HTML Studio & 8-slide deck snapshots
├── tasks/                             # 8 verified Harbor v0.25.0 pallets/click@8.5.1 Python task bundles
├── tasks_zod/                         # 2 verified Harbor v0.25.0 colinhacks/zod@v3.24.2 TypeScript task bundles
├── results/                           # report.json, multi_model_benchmark.json, zod_proof.json, diversity_repeatability.json, leaderboard.csv
├── tests/                             # 11-test unit, SWE-bench grading, Harbor schema, security & API test suite
└── docs/
    ├── TECHNICAL_EXPLANATION.md       # Official Deliverable #4: Architecture, assumptions, tool disclosure & fixes
    ├── submission_deck.pptx           # Official 11-slide Innodata AI Hackathon PPTX deck
    ├── solution_deck.html             # Printable 8-slide landscape deck
    └── SUBMISSION_KIT.md              # Portal submission brief + 2.5-minute walkthrough demo script
```

---

## Quickstart & Validation Commands

### 1. Environment Setup
```bash
# Linux / macOS
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt httpx

# Windows (PowerShell)
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt httpx
```

### 2. Run Full Automated Test Suite & Harbor Lint (All 10 Tasks)
```bash
# Unit, SWE-bench grading, Harbor v0.25.0 schema, security & FastAPI tests (11/11 pass)
pytest -v tests/

# Strict Harbor v0.25.0 lint across all 17 rules (0 findings on all 10 tasks)
harbor lint --select ALL tasks/* tasks_zod/*
```

### 3. End-to-End Task Generation, Zod Proof & Live Multi-Model Gemini Evaluation
```bash
# Offline deterministic pipeline + colinhacks/zod proof + k=3 diversity/repeatability audit
PYTHONPATH=. python generate.py --num-tasks 8 --workers 4 --zod-proof --repeat-k 3

# Live Multi-Model Gemini Evaluation (gemini-3.1-flash-lite vs gemini-3.5-flash-lite)
export GEMINI_API_KEY="your-gemini-api-key"
PYTHONPATH=. python scripts/run_live_multimodel_eval.py gemini-3.1-flash-lite,gemini-3.5-flash-lite
```

### 4. Official Harbor v0.25.0 Single-Task Verification
```bash
# Gate 1 (nop): unpatched Click 8.5.1 -> expects reward = 0.0 (all pass_to_pass pass)
harbor run -p tasks/click-option-mutually-exclusive-groups -a nop -k 1 -o /tmp/nop_out --no-delete -y

# Gate 2 (oracle): applies solution/solve.sh -> expects reward = 1.0 (all fail_to_pass + pass_to_pass pass)
harbor run -p tasks/click-option-mutually-exclusive-groups -a oracle -k 1 -o /tmp/oracle_out --no-delete -y
```

### 5. Launch the 5-Tab Observability Studio
```bash
uvicorn pipeline.api:app --host 127.0.0.1 --port 8000
# Open http://127.0.0.1:8000
```
