# Harbor v0.25.0 Automated Feature Verification & Mutation Report

- **Generated (UTC):** `2026-12-05T14:51:27.527630+00:00`
- **Target Repo & Pinned Release:** `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- **Task Scope:** 8 novel, non-upstream feature-development tasks across 4 balanced archetypes (`upstream_absent_verified = 8/8`)
- **Harbor Version:** `0.25.0` (Separate Verifier + Non-Root Agent + Pinned SHA-256 Images + SWE-bench Fractional Grading)
- **Fully Verified Tasks:** **8/8**
- **Gate 0 (Harbor Lint `--select ALL`):** `8/8` (0 findings)
- **Gate 0 (AST Zero-Leakage Audit):** `8/8` (0 leaks) · **Mean Spec Completeness:** `100.0/100`
- **Gate 1 (Fail-to-Pass `nop` = 0.0):** `8/8` (`pass_to_pass` on base: `115/115` pass, `fail_to_pass`: `0/36`)
- **Gate 2 (Oracle Pass `oracle` = 1.0):** `8/8` (`151/151` total checks: `36` F2P + `115` P2P)
- **Gate 2.5 (AST Mutation Kill Rate):** `8/8` (**44/45 mutants killed = 97.8%**)
- **Gate 3 (Baseline Agent Pass@1):** `1/8` (`12.5%`)

| Task | Archetype | Diff | ΔCC | Spec | Gate 1 `nop` (P2P / F2P) | Gate 2 `oracle` (P2P / F2P) | Gate 2.5 Mutation | Gate 3 Baseline (Taxonomy) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| `click-clirunner-json-result` | `formatting_and_output_layout` | easy | +5 | 100/100 | `0.0` (10/10 · 0/4) | `1.0` (10/10 · 4/4) | 3/3 (100%) | `1.0` (Solved) |
| `click-deprecated-replacement-guidance` | `validation_and_type_ux` | medium | +6 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (100%) | `0.0` (Syntax/Import Error) |
| `click-group-command-aliases` | `parser_and_group_rules` | easy | +7 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (100%) | `0.0` (Syntax/Import Error) |
| `click-group-default-command` | `parser_and_group_rules` | easy | +6 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 5/6 (83%) | `0.0` (Contract Mismatch) |
| `click-help-format-json` | `formatting_and_output_layout` | hard | +14 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (100%) | `0.0` (Edge-Case Regression) |
| `click-option-mutually-exclusive-groups` | `option_and_param_rules` | hard | +13 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (100%) | `0.0` (Contract Mismatch) |
| `click-option-requires-dependencies` | `option_and_param_rules` | hard | +20 | 100/100 | `0.0` (15/15 · 0/5) | `1.0` (15/15 · 5/5) | 6/6 (100%) | `0.0` (Contract Mismatch) |
| `click-regex-param-type` | `validation_and_type_ux` | medium | +9 | 100/100 | `0.0` (15/15 · 0/4) | `1.0` (15/15 · 4/4) | 6/6 (100%) | `0.0` (Syntax/Import Error) |
