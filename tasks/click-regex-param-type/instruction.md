# Feature Request: Add `click.RegexParamType` for regular-expression parameter validation

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `validation_and_type_ux`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Introduce a built-in RegexParamType parameter type exported from click supporting fullmatch/search regex validation, custom errors, metavars, and to_info_dict.

## Behavioral Requirements

- Define `class RegexParamType(ParamType[str])` in `click.types` with `name = "regex"` and re-export it as `click.RegexParamType` from `click/__init__.py`.
- Support `__init__(self, pattern: str | re.Pattern[str], flags: int = 0, fullmatch: bool = True, error_message: str | None = None)` storing compiled `self.pattern`, `self.fullmatch`, and `self.error_message`.
- In `convert(self, value, param, ctx)`, convert `value` to `str` and match with `self.pattern.fullmatch` when `fullmatch=True` or `self.pattern.search` when `fullmatch=False`.
- On mismatch, invoke `self.fail(...)` with `self.error_message` if provided, otherwise `f"{text!r} does not match pattern {self.pattern.pattern!r}."`.
- Implement `get_metavar(self, param, ctx)` returning `f"REGEX({self.pattern.pattern})"` and `to_info_dict(self)` including `pattern`, `flags`, and `fullmatch`.
- Export `click.RegexParamType` from the top-level `click` package (`/app/src/click/__init__.py`).

## Public API Contracts & Output Details

- click.RegexParamType(pattern: str | re.Pattern[str], flags: int = 0, fullmatch: bool = True, error_message: str | None = None)
- click.types.RegexParamType.convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> str
- click.types.RegexParamType.get_metavar(self, param: Parameter, ctx: Context) -> str | None
- click.types.RegexParamType.to_info_dict(self) -> dict[str, t.Any]

## Public API Surface

### `click.types.RegexParamType` (new class)

```python
class RegexParamType
```

The regex type validates string inputs against a regular expression.

### `click.types.RegexParamType.__init__` (new method)

```python
def __init__(self, pattern: str | re.Pattern[str], flags: int=0, fullmatch: bool=True, error_message: str | None=None) -> None
```

### `click.types.RegexParamType.to_info_dict` (new method)

```python
def to_info_dict(self) -> dict[str, t.Any]
```

### `click.types.RegexParamType.get_metavar` (new method)

```python
def get_metavar(self, param: Parameter, ctx: Context) -> str | None
```

### `click.types.RegexParamType.convert` (new method)

```python
def convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> str
```

### `click.types.RegexParamType.__repr__` (new method)

```python
def __repr__(self) -> str
```

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/__init__.py`, `/app/src/click/types.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
