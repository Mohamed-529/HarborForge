# click-factory/click-help-format-json

**Feature Task:** Add machine-readable `--help-json` option via `Context(help_json_option_names=...)`

- **Base Release / Commit:** `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`)
- **Upstream Absence Proof:** Verified absent at both `8.5.1` and `HEAD`
- **Archetype:** `formatting_and_output_layout` · **Difficulty:** `hard` · **Category:** `feature-development`
- **AST Complexity Score:** `47.15` (`ΔCC = +14`, coupling `20.0`)
- **Target Modules:** `src/click/core.py, src/click/decorators.py`
- **SWE-bench Verifier Suites:** `4` `fail_to_pass` feature tests + `15` `pass_to_pass` Click regression tests (fractional reward grading)
- **Zero-Leakage Audited:** Yes (`0` private symbols, line numbers, commit hashes, or test assertions in `instruction.md`)

## Verify with Harbor v0.25.0

```bash
harbor lint --select ALL .
harbor run -p . -a nop -k 1 -o /tmp/nop_out --no-delete -y      # Gate 1: reward = 0.0 (all pass_to_pass pass)
harbor run -p . -a oracle -k 1 -o /tmp/oracle_out --no-delete -y # Gate 2: reward = 1.0 (all tests pass)
```
