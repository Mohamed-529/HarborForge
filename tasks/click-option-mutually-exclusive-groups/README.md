# click-factory/click-option-mutually-exclusive-groups

**Feature Task:** Add mutually exclusive option groups via `Option(exclusive_group=...)`

- **Base Release / Commit:** `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- **Upstream Absence Proof:** Verified absent at both `8.5.1` and `HEAD`
- **Archetype:** `option_and_param_rules` · **Difficulty:** `hard` · **Category:** `feature-development`
- **AST Complexity Score:** `44.95` (`ΔCC = +13`, coupling `20.75`)
- **Target Modules:** `src/click/core.py, src/click/types.py`
- **SWE-bench Verifier Suites:** `5` `fail_to_pass` feature tests + `15` `pass_to_pass` Click regression tests (fractional reward grading)
- **Zero-Leakage Audited:** Yes (`0` private symbols, line numbers, commit hashes, or test assertions in `instruction.md`)

## Verify with Harbor v0.25.0

```bash
harbor lint --select ALL .
harbor run -p . -a nop -k 1 -o /tmp/nop_out --no-delete -y      # Gate 1: reward = 0.0 (all pass_to_pass pass)
harbor run -p . -a oracle -k 1 -o /tmp/oracle_out --no-delete -y # Gate 2: reward = 1.0 (all tests pass)
```
