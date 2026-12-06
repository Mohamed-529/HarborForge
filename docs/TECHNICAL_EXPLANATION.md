# Technical Explanation — Click Harbor Task Factory (Track 1)

**Target Repository:** [`pallets/click`](https://github.com/pallets/click) (BSD-3-Clause)  
**Pinned Stable Release / Commit:** Tag `8.5.1` · Full 40-char SHA `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  
**Task Interface:** Harbor Framework `v0.25.0` (`schema_version = "1.4"`, `harbor lint --select ALL` -> `0/17` findings)  
**Scope:** Automated **feature-development** coding task factory producing **8 substantively distinct, verified non-upstream feature tasks** across 4 orthogonal behavioral archetypes (zero bug-fix tasks, zero upstream commit leakage).

---

## 1. Architecture & Core Design Decisions

Rather than prompting an LLM to invent ad-hoc diffs or mining historical upstream GitHub commits (which are already memorized by frontier models and mix bug fixes with housekeeping), **Click Harbor Task Factory** implements a deterministic, 4-stage AST-driven synthesis and 5-gate verification architecture:

```mermaid
flowchart LR
    Repo["Local Clone: pallets/click@8.5.1\n(cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)"]
    Repo --> S1["Stage 1: AST Analyzer &\nNovel Feature Synthesizer\n(feature_synthesizer.py + stage1_miner.py)"]
    S1 --> S2["Stage 2: 6-Vector Anti-Leakage Scrubber\n& Spec Completeness Scorer (0-100)\n(stage2_spec_generator.py)"]
    S2 --> S3["Stage 3: Harbor v0.25.0 Packager\n& SWE-bench Grader Emitter\n(stage3_packager.py)"]
    S3 --> S4["Stage 4: 5-Gate Docker & AST Mutation\nVerification Harness\n(stage4_verifier.py + mutation_tester.py)"]
    S4 --> Out["Verified Tasks (tasks/)\nReports (results/report.json, leaderboard.csv)\nFastAPI Observability Studio (dashboard/)"]
```

### Key Architectural Decisions

1. **Why `pallets/click` at Release `8.5.1`?**
   - **Self-contained pure-Python runtime:** Editable install (`pip install --no-build-isolation --no-deps -e /app`) builds in <2 seconds inside `python:3.12-slim` with zero native C/C++ toolchains or Node lockfile drift.
   - **Rich built-in AST introspection:** Python's standard library `ast` module allows exact call-graph construction, McCabe cyclomatic complexity (`ΔCC`) delta computation, private-symbol scrubbing, and AST mutation injection without external parser binaries.
   - **Verified green release baseline:** Tag `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) is a recent stable release where Click's existing `pytest` suite passes cleanly (100% of our selected `pass_to_pass` tests pass on the unpatched base commit).
   - **Shared Docker layer caching:** Pinning all 8 tasks to the single verified `8.5.1` commit enables ~95% Docker layer cache reuse across both agent and verifier container builds.

2. **Novel Non-Upstream Feature Synthesis + Automated Upstream Absence Proof**
   - Every task synthesized by [`pipeline/feature_synthesizer.py`](../pipeline/feature_synthesizer.py) is a realistic, idiomatic CLI feature that **does not exist upstream** in `pallets/click`.
   - Before packaging, Stage 1 runs an automated **Upstream Non-Existence Proof** checking every feature's defining symbols (`exclusive_group`, `requires_options`, `aliases`, `default_command`, `RegexParamType`, `self.replacement`, `help_json_option_names`, `output_lines` / `Result.json`) against **both** tag `8.5.1` and `HEAD` of the cloned repository (`upstream_absent_verified = True` on all 8/8 tasks).
   - All reference patches are applied programmatically via exact AST-validated anchors, syntax-checked with `ast.parse()`, and converted to `git apply`-compatible unified diffs inside `solution/solve.sh`.

3. **Strict Harbor v0.25.0 Separate-Verifier Isolation & Zero-Leakage Defense-in-Depth**
   - **Prompt layer (Stage 2):** [`pipeline/stage2_spec_generator.py`](../pipeline/stage2_spec_generator.py) extracts strictly public API signatures from AST diffs, scrubs 6 leakage categories (`private_ast_symbol`, `private_module_path`, `git_commit_sha`, `pr_or_issue_ref`, `line_number_leak`, `test_function_name` & `test_assertion_snippet`), and computes a deterministic **0–100 Specification Completeness & Ambiguity Score** across 5 weighted dimensions.
   - **Container layer (Stage 3):**
     - `environment/Dockerfile` fetches ONLY `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`--depth 1`), deletes `.git`, and initializes a fresh 1-commit workspace owned by non-root user `agent`.
     - `task.toml` enforces `schema_version = "1.4"`, `verifier.environment_mode = "separate"`, `agent.user = "agent"`, and copies **only** `/app/src/click` from the agent container to the isolated verifier container (`tests/Dockerfile`).
     - Base images (`python:3.12-slim@sha256:5b5fe805...`) and Python packages (`flit-core==3.12.0`, `pytest==8.4.1`, `pytest-json-ctrf==0.3.5`) are strictly pinned, passing all 17 rules of `harbor lint --select ALL`.

4. **Exact SWE-bench Fractional Reward Grading (`tests/grade.py`)**
   - Every task ships:
     - `tests/fail_to_pass.json`: node IDs of the novel feature tests in `/tests/test_outputs.py`.
     - `tests/pass_to_pass.json`: node IDs of 10–15 real existing Click `8.5.1` regression tests in `/app/tests/test_*.py` discovered via Python AST scanning (`_discover_pass_to_pass_tests`).
     - `tests/grade.py`: executes both suites offline with `pytest -c /app/pyproject.toml` (honoring Click's strict `filterwarnings = ["error"]` configuration) and applies the exact Track 1 reward formula:
       - If **any** `pass_to_pass` regression test fails -> `reward = 0.0`.
       - Else if **all** `fail_to_pass` feature tests pass -> `reward = 1.0`.
       - Else -> `reward = round(passed_f2p / total_f2p, 4)` (exact share of passing feature tests).

5. **Gate 2.5 AST Mutation Testing Engine (`pipeline/mutation_tester.py`)**
   - Following the official recommendation to prove verifier test suites reject deliberately broken implementations, Gate 2.5 applies `solution/solve.sh` inside the isolated verifier container, parses the diff hunks to locate oracle-modified lines, and injects up to 6 diverse semantic AST mutations (`cond_negate`, `cmp_flip`, `return_none`, `bool_const_flip`, `bool_op_swap`).
   - Each mutant is compiled (`compile()`) and executed against `tests/test_outputs.py`; a mutant is **KILLED** if `pytest` exits non-zero. Tasks must achieve at least `65%` mutation kill rate to pass Gate 2.5.

---

## 2. Core Assumptions

1. **Backward compatibility of `to_info_dict()`:** Click's existing regression suite (`tests/test_info_dict.py`) asserts exact dictionary equality on default `Option`, `Command`, and `Group` metadata dictionaries. Every synthesized feature preserves default `to_info_dict()` keys unchanged when the new parameter is omitted/falsy, emitting the new key only when explicitly configured. This constraint is stated unambiguously in every `instruction.md`.
2. **Offline verifier determinism:** `tests/test.sh` and `tests/grade.py` make zero network calls and install zero packages at runtime; all dependencies are pre-baked into the SHA-256 pinned verifier image.
3. **Warning cleanliness:** Click's `pyproject.toml` configures `filterwarnings = ["error"]`. Both `grade.py` and `mutation_tester.py` pass `-c /app/pyproject.toml` so deprecation/runtime warnings are enforced identically to upstream Click CI.
4. **Docker daemon availability:** Stage 4 verification requires a running local Docker daemon with access to `harbor==0.25.0`. Stages 1–3 (`make generate`) and all unit/API tests (`make test`) can run without invoking Docker.
5. **Security scope:** None of the 8 tasks exploit vulnerabilities, execute untrusted network calls, or require external API keys/credentials; all features are standard developer-facing CLI enhancements.

---

## 3. Task Variation Strategy (8 Tasks Across 4 Orthogonal Archetypes)

To go well beyond superficial parameter renaming (and exceed the 5-task minimum), our factory generates **8 substantively different tasks** balanced **2 per archetype** across 4 orthogonal areas of CLI engineering, calibrated into `easy`, `medium`, and `hard` difficulty tiers from real AST McCabe Cyclomatic Complexity Delta (`ΔCC`), modified symbol count, and cross-file call-graph coupling:

| Archetype | Task Slug | Behavioral Domain & Core Engineering Rules | Modules Touched | Calibrated Difficulty |
| :--- | :--- | :--- | :--- | :---: |
| `option_and_param_rules` | `click-option-mutually-exclusive-groups` | Cross-parameter mutual exclusion validation (`exclusive_group`), ignoring defaults via `ParameterSource`, emitting `UsageError` on conflicts, `[exclusive: ...]` help suffix | `core.py`, `types.py` | **hard** |
| `option_and_param_rules` | `click-option-requires-dependencies` | Cross-parameter dependency graph (`requires_options`), accepting CLI or env-var satisfied prerequisites, string/sequence normalization, `[requires: ...]` help suffix | `core.py`, `types.py` | **hard** |
| `parser_and_group_rules` | `click-group-command-aliases` | Group alias registry (`aliases`), canonical resolution preserving primary command precedence over aliases, non-duplicate `list_commands()`, `(aliases: ...)` help suffix | `core.py` | **easy** |
| `parser_and_group_rules` | `click-group-default-command` | Default subcommand fallback (`default_command`), forwarding unmatched positional args, preserving group `--help`, raising `UsageError` when default command missing | `core.py` | **easy** |
| `validation_and_type_ux` | `click-regex-param-type` | New public `click.RegexParamType` (`ParamType` subclass) exported from `click`, supporting `fullmatch`/`search`, compiled regexes, `flags`, custom `error_message`, `metavar` | `types.py`, `__init__.py` | **medium** |
| `validation_and_type_ux` | `click-deprecated-replacement-guidance` | Structured migration hints (`replacement`) on `Command` and `Parameter`, augmenting `DeprecationWarning` and `(DEPRECATED: ...)` help text across custom/boolean deprecation modes | `core.py` | **medium** |
| `formatting_and_output_layout` | `click-help-format-json` | Machine-readable CLI schema flag via `Context(help_json_option_names=...)` + `decorators.help_json_option`, context inheritance to subcommands, user-flag collision avoidance | `core.py`, `decorators.py` | **hard** |
| `formatting_and_output_layout` | `click-clirunner-json-result` | Structured test inspection helpers `Result.output_lines` and `Result.json(**kwargs)` isolating stdout JSON from stderr noise with diagnostic `ValueError` messages | `testing.py` | **easy** |

---

## 4. Reused Components, Tools & Model Disclosure

Per the official Innodata AI Hackathon disclosure policy, all reused open-source components, tools, and AI models are declared explicitly below:

### Reused Open-Source Components & Libraries
- **Starter Repository:** [`pallets/click`](https://github.com/pallets/click) release `8.5.1` (BSD-3-Clause) — cloned locally into `.cache/click/` and checked out inside containers at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.
- **Harbor Framework (`harbor==0.25.0`):** Task schema (`TaskConfig`), linter (`harbor lint --select ALL`), container orchestration (`harbor run`), and `BaseAgent` interface.
- **Python 3.12 Standard Library:** `ast`, `difflib`, `json`, `re`, `subprocess`, `concurrent.futures`, `csv`.
- **Third-Party Python Tooling:** `gitpython`, `pytest==8.4.1`, `pytest-json-ctrf==0.3.5`, `flit-core==3.12.0`, `pydantic`, `tomli-w`, `rich`, `fastapi`, `uvicorn`, `python-pptx`, `Pillow`.
- **Docker Base Image:** `python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016`.

### AI Models & Coding Agents Disclosure
- **Development & Audit Assistance:** The Google Antigravity coding agent (powered by Gemini) assisted in designing, implementing, debugging, and verifying the Python pipeline modules (`pipeline/`), FastAPI Observability Studio (`dashboard/`), unit/API test suite (`tests/test_pipeline.py`), and submission documentation. The open-source [`codexstar69/bug-hunter`](https://github.com/codexstar69/bug-hunter) deterministic risk-triage and Hunter/Skeptic/Referee audit framework was used to perform adversarial security and reliability review.
- **Live Multi-Model Evaluation & Live Studio Forge Models:** Live Gate 3 blind evaluations (`16` trials recorded in `results/multi_model_benchmark.json`) and Live Studio Forge verification were executed against **`gemini-3.1-flash-lite`** and **`gemini-3.5-flash-lite`** via the Google Gemini API (`GEMINI_API_KEY` read strictly from environment variables; zero keys stored in the repository).
- **Runtime Pipeline Execution (Offline / Zero-Model-Dependency):** Running `make generate`, `make demo`, `make verify`, `make lint`, `make test`, and `make dashboard` requires **no LLM API calls** — all 8 primary Track 1 tasks (`tasks/`, strictly targeting our single chosen starter repository `pallets/click@8.5.1`), specs, patches, tests, Harbor trials, and Gate 2.5 AST mutations execute 100% deterministically offline. (An optional, separate `tasks_zod/` folder demonstrates architectural portability to TypeScript `colinhacks/zod@v3.24.2` without altering the primary 8-task `pallets/click@8.5.1` submission suite.)
- **Optional Pluggable LLM Mode:** Both Live Studio Forge (`/api/forge`) and Gate 3 (`ClickBaselineAgent` / `scripts/run_live_multimodel_eval.py`) expose configurable `--eval-models` flags so evaluators can benchmark any Gemini or LiteLLM-supported model directly against the 8 Harbor tasks.

---

## 5. Validation Evidence & Documented Fixes

### Live Verification Summary (All 8 Tasks — `pallets/click@8.5.1`)
*(Updated automatically from live `results/report.json` after full end-to-end verification.)*

<!-- LIVE_METRICS_START -->
- **Pinned Release / Base Commit:** `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- **Fully Verified Tasks:** **8 / 8** (`upstream_absent_verified = 8/8`)
- **Gate 0 (Harbor Lint `--select ALL`):** `8/8` PASS (`0` findings across all 17 Harbor rules)
- **Gate 0 (AST Zero-Leakage & Spec Completeness):** `8/8` PASS (`0` leaks) · **`100.0 / 100`** mean Spec Completeness
- **Gate 1 (Fail-to-Pass `nop` = `0.0`):** `8/8` PASS (`115/115` real Click 8.5.1 `pass_to_pass` pass; `0/36` `fail_to_pass` pass)
- **Gate 2 (Oracle Pass `oracle` = `1.0`):** `8/8` PASS (**`151/151`** total checks pass: `36/36` F2P + `115/115` P2P)
- **Gate 2.5 (AST Mutation Kill Rate):** `8/8` PASS (**`44/45` AST mutants killed = `97.8%`**; 7 tasks at 100%, 1 task at 83%)
- **Gate 3 (`ClickBaselineAgent` Pass@1):** **`Oracle 100% · Base 12.5% · Nop 0%`** (`1/8` solved, `8/8` sandbox isolation confirmed)
- **Failure Taxonomy (7 failed baseline trials):** `3 Syntax/Import Error`, `3 Contract Mismatch`, `1 Edge-Case Regression`, `0 Partial Fix`

| Task Slug | Archetype | Diff | ΔCC | Spec | Gate 1 `nop` (P2P · F2P) | Gate 2 `oracle` (P2P · F2P) | Gate 2.5 MutKill | Gate 3 Baseline (Taxonomy) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `click-clirunner-json-result` | `formatting_and_output_layout` | easy | +5 | 100/100 | `0.0` (10/10 · 0/4) | `1.0` (10/10 · 4/4) | 3/3 (**100%**) | `1.0` (Solved) |
| `click-deprecated-replacement-guidance` | `validation_and_type_ux` | medium | +6 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |
| `click-group-command-aliases` | `parser_and_group_rules` | easy | +7 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |
| `click-group-default-command` | `parser_and_group_rules` | easy | +6 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 5/6 (**83%**) | `0.0` (Contract Mismatch) |
| `click-help-format-json` | `formatting_and_output_layout` | hard | +14 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Edge-Case Regression) |
| `click-option-mutually-exclusive-groups` | `option_and_param_rules` | hard | +13 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) |
| `click-option-requires-dependencies` | `option_and_param_rules` | hard | +20 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (**100%**) | `0.0` (Contract Mismatch) |
| `click-regex-param-type` | `validation_and_type_ux` | medium | +9 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (**100%**) | `0.0` (Syntax/Import Error) |
<!-- LIVE_METRICS_END -->

### Documented Issues Discovered & Engineering Fixes Applied During Development

1. **Docker `network_mode = "no-network"` rejection in Harbor v0.25.0 Docker provider:**
   - *Symptom:* `harbor run` raised `ValueError: network_mode='no-network' is not supported by EnvironmentType.DOCKER`.
   - *Fix:* Configured `network_mode = "public"` in `[environment]` while enforcing offline-only execution inside `tests/test.sh` & `tests/grade.py` (zero downloads or `pip install` at runtime), passing `harbor lint --select ALL`.
2. **Upstream symbol collision on early feature draft (`envvar_prefix` vs. existing `auto_envvar_prefix`):**
   - *Symptom:* Automated Upstream Non-Existence Proof detected partial naming overlap with Click's existing `auto_envvar_prefix` at `8.5.1`.
   - *Fix:* Replaced Feature #2 with `click-option-requires-dependencies` (`requires_options`), verified 100% absent at both `8.5.1` and `HEAD`.
3. **Baseline `nop` leak on `test_deprecated_without_replacement_preserves_existing_format`:**
   - *Symptom:* A backward-compatibility test that omitted `replacement=None` would pass even on unpatched `8.5.1`, producing fractional reward `0.25` instead of `0.0` on `nop`.
   - *Fix:* Updated the test to explicitly pass `replacement=None` and assert `legacy.replacement is None`, guaranteeing `0/4` `fail_to_pass` passes on `nop` (`reward = 0.0`) while validating unchanged help output when `replacement` is `None`.
4. **80-column help wrapping split `--new-flag` across lines in `click-deprecated-replacement-guidance`:**
   - *Symptom:* During initial Gate 2 Oracle validation, `click-deprecated-replacement-guidance` returned live fractional reward `0.7500` (`pass_to_pass=15/15`, `fail_to_pass=3/4`) because Click's default 80-column help formatter wrapped `--new-flag` as `--new-\n                   flag`.
   - *Fix:* Passed `terminal_width=120` to `runner.invoke(cli, ["--help"], terminal_width=120)` in `test_deprecated_option_replacement_with_custom_reason`, confirming full `1.0` Oracle pass (`4/4` F2P + `15/15` P2P) and preserving the `0.7500` run as live proof of our SWE-bench fractional reward grader.
5. **Raw string escaping in `ClickBaselineAgent` heuristic heredoc:**
   - *Symptom:* Non-raw triple-quoted Python script inside `baseline_agent.py` expanded `"\n"` into a literal newline inside the container heredoc (`SyntaxError` on `click-clirunner-json-result`).
   - *Fix:* Converted the heredoc command string to a raw literal (`r"""..."""`), restoring clean `1/8 (12.5%)` baseline Pass@1 vs. `100%` Oracle vs. `0%` Nop.
6. **Equivalent AST mutants on function signature defaults in Gate 2.5:**
   - *Symptom:* Flipping boolean default values inside `ast.arguments` produced equivalent mutants when tests passed explicit keyword arguments.
   - *Fix:* Excluded `ast.arguments` default nodes in `_inside_docstring_or_annotation` inside `pipeline/mutation_tester.py`, focusing mutations strictly on executable control flow and return semantics.
7. **Click `__init__.__getattr__` error signature in Failure Taxonomy:**
   - *Symptom:* Missing top-level export `click.RegexParamType` raised `AttributeError: RegexParamType` (via Click's custom `__getattr__`), which initially fell through to `Edge-Case Regression`.
   - *Fix:* Extended `_SYNTAX_IMPORT_RE` in `pipeline/failure_taxonomy.py` to classify missing top-level Click class exports accurately under `Syntax/Import Error`.

---

## 5.5 Blind Spec-Only Solvability Proof & SOTA Benchmark Comparison

### Blind Spec-Only Solvability Proof
To verify that our zero-leakage `instruction.md` files are genuinely solvable without access to verifier tests or oracle diffs, we evaluated live Gemini models (`gemini-3.1-flash-lite` and `gemini-3.5-flash-lite`) strictly blind against `instruction.md` and unpatched `/app/src/click@8.5.1` source files (`16` total trials in `results/multi_model_benchmark.json`). `gemini-3.1-flash-lite` achieved **`3/8 (37.5%)` exact `1.0` Pass@1** (`0.4562` mean fractional reward across `0.25`, `0.40`, and `1.0` scores), outperforming `gemini-3.5-flash-lite` (`1/8 = 12.5%`, `0.2062` mean fractional reward) and `Nop` (`0.0%`), while trailing `Oracle` (`100.0%`).

### SOTA Benchmark Comparison

| Capability Dimension | **HarborForge (Ours)** | Naive LLM Task Generators | SWE-bench (Commit Replay) | SWE-smith |
| :--- | :---: | :---: | :---: | :---: |
| **(a) Non-Upstream Novel Features** | **100% novel** (verified absent in `8.5.1` & `HEAD`) | Unverified / often trivial | Historical upstream bug fixes | Synthetic bug injection |
| **(b) Test Strictness Verification** | **97.8% AST Mutation Kill Rate** (`44/45` killed) | None | PR-author tests only | Execution check only |
| **(c) Anti-Leakage Enforcement** | **6-Vector AST Scrubber** + `100/100` Spec Score | None | Raw GitHub issue text | LLM-generated prose |
| **(d) Grading Granularity** | **SWE-bench Fractional Reward** + `115` P2P Regressions | Binary pass/fail | Binary resolved/unresolved | Binary pass/fail |
| **(e) Multi-Language / Multi-Repo Proof** | **`pallets/click` (Python) + `colinhacks/zod` (TypeScript)** | Single toy repo | Python-centric | Python-focused |
| **(f) Repeatability & Determinism** | **`k=3` SHA-256 deterministic** (`0.0%` flakiness) | Non-deterministic | Container-dependent | Variable stability |
| **(g) Live Multi-Model Separation** | **Oracle `100%` > `3.1-flash-lite` `37.5%` > `3.5-flash-lite` `12.5%` > Nop `0%`** | Unbenchmarked | Post-hoc evaluation | Post-hoc evaluation |

---

## 6. Reproducing Every Result

```bash
# 1. Install pinned environment
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# 2. Run complete 4-stage pipeline + 5-gate Docker & AST Mutation verification
make demo

# 3. Verify all 17 Harbor v0.25.0 lint rules & unit/API test suite
make lint
make test

# 4. Run official Harbor v0.25.0 validation commands on any individual task
harbor run -p tasks/click-option-mutually-exclusive-groups -a nop -k 1 -o /tmp/nop_out --no-delete -y
harbor run -p tasks/click-option-mutually-exclusive-groups -a oracle -k 1 -o /tmp/oracle_out --no-delete -y

# 5. Launch the interactive FastAPI Observability Studio
make dashboard
```
