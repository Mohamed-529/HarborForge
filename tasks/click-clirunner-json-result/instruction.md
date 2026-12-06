# Feature Request: Add `Result.json` and `Result.output_lines` helpers to `click.testing.Result`

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `formatting_and_output_layout`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Extend Click's CliRunner Result object with structured JSON parsing (with clear error diagnostics) and line-split output inspection.

## Behavioral Requirements

- Add an `output_lines` property on `click.testing.Result` returning `self.output.splitlines`.
- Add `Result.json(self, **kwargs: t.Any) -> t.Any` that parses `self.stdout` (falling back to `self.output` if `self.stdout` is blank) using `json.loads(raw, **kwargs)`.
- Ignore stderr noise when valid JSON is written to stdout.
- Raise `ValueError` containing `"empty CLI output"` and `exit_code` when output is blank, and `ValueError` containing `"Invalid JSON in CLI output"` and `exit_code` when decoding fails.

## Public API Contracts & Output Details

- click.testing.Result.output_lines -> list[str]
- click.testing.Result.json(self, **kwargs: t.Any) -> t.Any

## Public API Surface

### `click.testing.Result` (updated class)

```python
class Result
```

Holds the captured result of an invoked CLI script.

### `click.testing.Result.output_lines` (new method)

```python
def output_lines(self) -> list[str]
```

Return `self.output` split into individual lines without line endings.

### `click.testing.Result.json` (new method)

```python
def json(self, **kwargs: t.Any) -> t.Any
```

Parse `self.stdout` (or `self.output` if stdout is empty) as JSON.

Raises `ValueError` with exit code and output context if decoding fails.

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/testing.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
