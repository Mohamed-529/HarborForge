# Submission Kit — Click Harbor Task Factory (`pallets/click@8.5.1` · Harbor v0.25.0)

Ready-to-paste portal submission copy, 2.5-minute demo walkthrough script, and official deliverables guide for **Innodata AI Hackathon — Track 1: Coding Task Factory**.

---

## 1. Portal Submission Fields

### Prototype Brief (990 / 1024 chars)
> Built an automated, deterministic Coding Task Factory & Observability Studio compliant with Harbor v0.25.0 and Track 1 specs, targeting `pallets/click` at verified release `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`). Instead of mining memorized upstream bug fixes, Stage 1 uses Python `ast` to synthesize 8 brand-new, non-upstream feature tasks balanced across 4 archetypes (`option_and_param_rules`, `parser_and_group_rules`, `validation_and_type_ux`, `formatting_and_output_layout`), verified absent at both `8.5.1` and `HEAD` and calibrated via McCabe `ΔCC` + coupling. Stage 2 enforces a 6-vector Zero-Leakage Auditor (0 leaks) and 0–100 Spec Scorer (100/100). Stage 3 emits separate-verifier Harbor v0.25.0 bundles (`0/17` lint findings) with SWE-bench `fail_to_pass.json`, `pass_to_pass.json`, and fractional `grade.py`. Stage 4 proves `nop=0.0` (115/115 P2P), `oracle=1.0` (151/151), **97.8% AST Mutation Kill (44/45)**, and **Oracle 100% · Base 12.5%** in a FastAPI Studio.

### Technology Stack
`Python 3.12, Harbor v0.25.0, Docker (SHA-256 Pinned), Pytest 8.4.1, pytest-json-ctrf, Python AST Module (Synthesis, Call-Graph, McCabe ΔCC & 5-Operator Mutation Engine), GitPython, Pydantic v2, FastAPI, Vanilla HTML/CSS/SVG Observability Studio, python-pptx, Rich`

---

## 2. Official 5 Deliverables Checklist

| # | Official Deliverable | Repository Path | Status |
| :-: | :--- | :--- | :---: |
| 1 | **Runnable Source Code** | `generate.py`, `pipeline/`, `dashboard/`, `Makefile`, `tests/test_pipeline.py` | Complete |
| 2 | **Sample Task Outputs** | `tasks/` — 8 verified Harbor v0.25.0 bundles pinned to `pallets/click@8.5.1` (`base_commit` recorded in `task.toml`) | 8 / 8 Verified |
| 3 | **Validation Evidence** | `results/report.json`, `results/verification_summary.md`, `results/leaderboard.csv`, `results/leakage_audit.json`, `results/harbor_jobs/`, Gate 2.5 AST Mutation (`44/45 = 97.8%`) | 100% Verified |
| 4 | **Technical Explanation** | `docs/TECHNICAL_EXPLANATION.md` (architecture, assumptions, variation strategy, documented fixes, full tool/model disclosure) | Complete |
| 5 | **Submission Deck & Walkthrough** | `docs/submission_deck.pptx` (official 11-slide Innodata template, 496 KB) + `docs/solution_deck.html` (8-slide PDF deck) + Demo Script below | Complete |

---

## 3. 2.5-Minute Walkthrough Demo Script

### 0:00 – 0:30 · Official Track 1 Alignment & Novel Feature Strategy
- Open `README.md` / `docs/submission_deck.pptx` Slide 1–3.
- Explain why we pin `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) and programmatically synthesize **8 brand-new, non-upstream features** (zero bug fixes, zero git-history memorization, verified absent at both `8.5.1` and `HEAD`).

### 0:30 – 1:20 · Live Terminal Demo (`make lint` + Official `harbor run` Matrix)
```bash
source .venv/bin/activate
make lint
harbor run -p tasks/click-option-mutually-exclusive-groups -a nop -k 1 -o /tmp/demo_nop --no-delete -y
harbor run -p tasks/click-option-mutually-exclusive-groups -a oracle -k 1 -o /tmp/demo_oracle --no-delete -y
cat results/verification_summary.md
```
- Call out on screen:
  - `harbor lint --select ALL`: **0 findings across all 17 rules** on all 8 tasks.
  - Gate 1 (`nop`): exact **`0.0`** — all **115/115** existing Click `8.5.1` `pass_to_pass` tests pass while all **36/36** novel `fail_to_pass` tests fail.
  - Gate 2 (`oracle`): exact **`1.0`** — all **151/151** tests pass (`36` F2P + `115` P2P).
  - Gate 2.5 (AST Mutation Testing): **44/45 AST mutants killed (97.8%)** — proving zero weak/trivial tests!

### 1:20 – 2:15 · FastAPI Observability Studio Walkthrough
```bash
make dashboard
# Open http://localhost:8000 locally
```
- **Tab 1 — Verification Matrix:** Show all 8 non-upstream Click `8.5.1` tasks across 4 archetypes (`option_and_param_rules`, `parser_and_group_rules`, `validation_and_type_ux`, `formatting_and_output_layout`), 3 difficulty tiers, and live `P2P · F2P` badges.
- **Tab 2 — Task & Diff Inspector:** Click `click-option-mutually-exclusive-groups` -> show zero-leakage `instruction.md` (`Spec 100/100`), colorized `solve.sh` diff, `fail_to_pass.json`, `pass_to_pass.json`, `grade.py`, and **Gate 2.5 Mutants** (`6/6 KILLED`) alongside live `reward.txt` badges and sandbox telemetry (`user=agent · commits=1 · /tests=ISOLATED`).
- **Tab 3 — AST Dependency Graph:** Show modified public symbols, scrubbed private helpers (`_format_deprecated_label` on `click-deprecated-replacement-guidance`), and cross-file call-graph edges.
- **Tab 4 — Benchmark & Failure Taxonomy:** Show **`Oracle 100% · Base 12.5% · Nop 0%`**, 4-class Failure Taxonomy (`3 Syntax/Import Error`, `3 Contract Mismatch`, `1 Edge-Case Regression`), and click **Export CSV / JSON**.

### 2:15 – 2:30 · Reproducibility & Closing
- Run `make test` to show 100% unit, SWE-bench fractional reward, Harbor schema, and FastAPI endpoint test pass.
- Point judges to `docs/TECHNICAL_EXPLANATION.md` and `docs/submission_deck.pptx` (remember to replace `[Your Team Name]` and `[Your Name]` on Slide 1 before uploading!).
