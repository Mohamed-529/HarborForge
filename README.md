# Click Harbor Task Factory (`pallets/click@8.5.1` · Harbor v0.25.0)

Automated, deterministic **Novel Feature Coding Task Factory, AST Mutation Verification Harness, and Web Observability Studio** strictly compliant with **Harbor v0.25.0** and the **Innodata AI Hackathon (Track 1)** specification, targeting [`pallets/click`](https://github.com/pallets/click) release **`8.5.1`** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

### Why This Pipeline Stands Apart
- **100% Non-Upstream Feature Tasks (Zero Bug Fixes):** Programmatically synthesizes **8 brand-new CLI feature tasks** at a single verified release commit (`8.5.1`) with an automated **Upstream Non-Existence Proof** against both tag `8.5.1` and `HEAD` (`8/8` verified absent).
- **Exact SWE-bench Fractional Reward Grading:** Every task includes `tests/fail_to_pass.json` (`36` novel feature tests), `tests/pass_to_pass.json` (`115` real existing Click `8.5.1` regression tests), and offline `tests/grade.py` implementing the exact Track 1 fractional reward rule (`0.0` if any regression fails, `1.0` if all feature tests pass, else `passed_f2p / total_f2p`).
- **5-Gate + AST Mutation Verification Harness:**
  - **Gate 0:** `harbor lint --select ALL` (`8/8` · `0/17` findings) + 6-Vector AST Zero-Leakage Audit (`0` leaks) + Deterministic 0–100 Spec Completeness Scorer (**`100.0/100`** mean).
  - **Gate 1 (`nop`):** `8/8` exact `0.0` (`115/115` Click `8.5.1` `pass_to_pass` pass; `0/36` `fail_to_pass` pass).
  - **Gate 2 (`oracle`):** `8/8` exact `1.0` (**`151/151`** total checks pass).
  - **Gate 2.5 (AST Mutation Testing):** `8/8` PASS — **`44/45` semantic AST mutants killed (`97.8%` mean kill rate)** inside isolated verifier Docker containers.
  - **Gate 3 (Live Multi-Model Gemini Benchmark & Sandbox Telemetry):** **`Oracle 100% · gemini-3.1-flash-lite 37.5% (0.4562 frac) · gemini-3.5-flash-lite 12.5% (0.2062 frac) · Nop 0%`** (`16` live Gemini trials recorded in `results/multi_model_benchmark.json` + `results/report.json`, exercising real fractional rewards `0.25`/`0.40`/`1.0` and all 4 failure taxonomy classes).
- **Multi-Model Gate 3 Agent Benchmarking (`GEMINI_API_KEY`):** `pipeline/baseline_agent.py` implements a multi-turn Gemini coding agent (`gemini-2.5-flash` vs `gemini-2.5-pro`) with full-file context, `git apply` + smoke-test self-repair, token/latency telemetry, and an honest `offline_no_api_key` fallback (zero hardcoded cheats).
- **Repo-Agnostic Dynamic Factory + `colinhacks/zod` 2nd-Codebase Proof:** `pipeline/dynamic_synthesizer.py` analyzes both **Python** and **TypeScript** repositories for public extension seams and packages **2 verified TypeScript Harbor v0.25.0 tasks** for official hackathon repo [`colinhacks/zod@v3.24.2`](https://github.com/colinhacks/zod) (`tasks_zod/` + `results/zod_proof.json`) alongside the primary 8-task `pallets/click@8.5.1` suite.
- **Quantitative Diversity Matrix & `k=3` Repeatability Audit:** `pipeline/diversity_repeatability.py` computes pairwise Jaccard distance, Shannon archetype entropy, cross-repo/cross-language spread, and `k=3` SHA-256 determinism / `0.0%` flakiness verification (`results/diversity_repeatability.json`).
- **Interactive 5-Tab FastAPI Observability Studio & Live Forge:** 5-tab Web Studio (`make dashboard`) featuring **Live Studio Forge** (`POST /api/forge`), multi-model status (`GET /api/models`), diversity/repeatability view (`GET /api/diversity`), official 11-slide Innodata PPTX deck (`docs/submission_deck.pptx`), and complete technical specification (`docs/TECHNICAL_EXPLANATION.md`).

---

## Architecture (4-Stage Novel Feature Factory + 5-Gate Verification)

```mermaid
flowchart LR
    Repo["pallets/click @ 8.5.1<br/>(cf19179e8e...6fb1)"] --> S1["Stage 1: AST Analyzer &<br/>Novel Feature Synthesizer<br/>(ΔCC + Coupling + Upstream Proof)"]
    S1 --> S2["Stage 2: 6-Vector Zero-Leakage Scrubber<br/>+ Spec Completeness Scorer (0-100)"]
    S2 --> S3["Stage 3: Harbor v0.25.0 Packager<br/>(base_commit + fail_to_pass + pass_to_pass + grade.py)"]
    S3 --> S4["Stage 4: 5-Gate Docker &<br/>AST Mutation Verification Harness"]

    S4 --> G0["Gate 0: harbor lint ALL (17 rules)<br/>+ Zero-Leakage + Upstream Absent"]
    S4 --> G1["Gate 1: Baseline (nop)<br/>reward=0.0 (115/115 P2P pass)"]
    S4 --> G2["Gate 2: Oracle (oracle)<br/>reward=1.0 (151/151 tests pass)"]
    S4 --> G25["Gate 2.5: AST Mutation Kill<br/>44/45 mutants killed (97.8%)"]
    S4 --> G3["Gate 3: Agent Benchmark<br/>Oracle 100% · Base 12.5% · Nop 0%"]

    G0 & G1 & G2 & G25 & G3 --> Out["results/report.json + leaderboard.csv<br/>+ FastAPI Observability Studio"]
```

---

## Verified 8-Task Matrix (`pallets/click@8.5.1` — 8/8 Fully Verified)

All 8 non-upstream feature tasks are balanced across **4 behavioral archetypes** (`option_and_param_rules`, `parser_and_group_rules`, `validation_and_type_ux`, `formatting_and_output_layout`) and **3 AST-calibrated difficulty tiers** (`3 Easy · 2 Medium · 3 Hard`):

| Task Slug | Archetype | Diff | ΔCC | Coupling | Spec | Gate 1 `nop` (P2P · F2P) | Gate 2 `oracle` (P2P · F2P) | Gate 2.5 MutKill | Gate 3 Baseline (Taxonomy) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `click-clirunner-json-result` | `formatting_and_output_layout` | easy | +5 | 0.2 | 100/100 | `0.0` (10/10 · 0/4) | `1.0` (10/10 · 4/4) | 3/3 (**100%**) | `1.0` (Solved) |
| `click-deprecated-replacement-guidance` | `validation_and_type_ux` | medium | +6 | 17.2 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |
| `click-group-command-aliases` | `parser_and_group_rules` | easy | +7 | 17.2 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |
| `click-group-default-command` | `parser_and_group_rules` | easy | +6 | 17.2 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 5/6 (**83%**) | `0.0` (Contract Mismatch) |
| `click-help-format-json` | `formatting_and_output_layout` | hard | +14 | 20.0 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Edge-Case Regression) |
| `click-option-mutually-exclusive-groups` | `option_and_param_rules` | hard | +13 | 20.8 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) |
| `click-option-requires-dependencies` | `option_and_param_rules` | hard | +20 | 20.8 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) |
| `click-regex-param-type` | `validation_and_type_ux` | medium | +9 | 20.8 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |

---

## Repository Layout

```text
click-harbor-factory/
├── Makefile                       # 1-command workflows: make demo, make dashboard, make lint, make test, make deck
├── generate.py                    # End-to-end 4-stage CLI orchestrator (concurrent Docker verification)
├── pyproject.toml                 # Project metadata & dependencies
├── requirements.txt               # Pinned Harbor v0.25.0 & tooling requirements
├── dashboard/                     # Interactive Web Observability Studio (served by FastAPI on :8000)
│   ├── index.html                 # 4-view studio: Matrix, Diff/SWE-bench/Mutant Inspector, AST Graph, Analytics
│   ├── styles.css                 # Clean Vanilla CSS editorial design system (Light + Dark mode)
│   └── app.js                     # Live FastAPI client, diff highlighter, SVG AST call-graph renderer
├── pipeline/
│   ├── config.py                  # Pinned Click 8.5.1 & Zod v3.24.2 SHAs, Harbor v0.25.0 constants & Gemini defaults
│   ├── feature_synthesizer.py     # AST-guided novel feature synthesizer + Upstream Non-Existence Proof (Click)
│   ├── dynamic_synthesizer.py     # Repo-agnostic Python/TypeScript AST seam scanner, LLM forge & colinhacks/zod proof
│   ├── diversity_repeatability.py # Pairwise Jaccard diversity matrix, Shannon entropy & k=3 determinism/flakiness audit
│   ├── stage1_miner.py            # Stage 1: AST diff, McCabe ΔCC, cross-file coupling & call-graph exporter
│   ├── stage2_spec_generator.py   # Stage 2: 6-vector anti-leakage scrubber + 0-100 spec completeness scorer
│   ├── stage3_packager.py         # Stage 3: Strict Harbor v0.25.0 packager + SWE-bench fractional grade.py
│   ├── stage4_verifier.py         # Stage 4: 5-gate Docker harness (`-k 1 -y`), multi-model Gate 3 & leaderboard exporter
│   ├── mutation_tester.py         # Gate 2.5: Python AST mutation injection & kill-rate engine (44/45 = 97.8%)
│   ├── failure_taxonomy.py        # Automated 4-category agent failure classifier (P2P + F2P CTRF aware)
│   ├── baseline_agent.py          # Harbor v0.25.0 multi-model Gemini coding agent (Flash vs Pro) + offline telemetry
│   └── api.py                     # FastAPI Observability Studio server, REST inspector & Live Forge (`/api/forge`)
├── tasks/                         # 8 verified Harbor v0.25.0 pallets/click@8.5.1 feature bundles
├── tasks_zod/                     # 2 verified Harbor v0.25.0 colinhacks/zod@v3.24.2 TypeScript feature bundles
├── results/                       # report.json, leaderboard.csv, leakage_audit.json, ast_graphs/, harbor_jobs/
├── tests/                         # Unit, SWE-bench grading & API test suite (`pytest -v`)
└── docs/
    ├── TECHNICAL_EXPLANATION.md   # Official Deliverable #4: Architecture, assumptions, tool disclosure & fixes
    ├── submission_deck.pptx       # Official 11-slide Innodata AI Hackathon PPTX deck (<500 KB)
    ├── solution_deck.html         # Printable 8-slide landscape deck
    └── SUBMISSION_KIT.md          # Portal submission brief + 2.5-minute walkthrough demo script
```

---

## Quickstart & Official Harbor Validation Commands

### 1. Environment Setup
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Full End-to-End 8-Task Pipeline + Multi-Model Gate 3 + Zod Proof
```bash
# Offline deterministic run + 2nd-codebase colinhacks/zod proof + k=3 repeatability audit
PYTHONPATH=. python generate.py --num-tasks 8 --workers 4 --zod-proof --repeat-k 3

# Live Multi-Model Gate 3 Evaluation (Gemini 2.5 Flash vs Gemini 2.5 Pro)
export GEMINI_API_KEY="your-key-here"
PYTHONPATH=. python generate.py --verify-only --eval-models gemini-2.5-flash,gemini-2.5-pro --workers 4
```

### 3. Official Track 1 Validation Matrix Commands (Harbor v0.25.0)
```bash
# Lint all 8 task packages against all 17 Harbor rules (0 findings)
make lint

# Baseline (nop) check — leaves Click 8.5.1 untouched; expects reward = 0.0 (all pass_to_pass pass)
harbor run -p tasks/click-option-mutually-exclusive-groups -a nop -k 1 -o /tmp/nop_out --no-delete -y

# Oracle check — applies solution/solve.sh; expects reward = 1.0 (all fail_to_pass + pass_to_pass pass)
harbor run -p tasks/click-option-mutually-exclusive-groups -a oracle -k 1 -o /tmp/oracle_out --no-delete -y
```

### 4. Interactive Web Studio, Unit Tests & Official Deck
```bash
make test       # Run unit, SWE-bench grading, Harbor schema & FastAPI tests
make dashboard  # Launch Observability Studio on http://localhost:8000
make deck       # Regenerate docs/submission_deck.pptx from live results/report.json
```
