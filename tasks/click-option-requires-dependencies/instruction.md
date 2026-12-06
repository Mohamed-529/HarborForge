# Feature Request: Add declarative option dependencies via `Option(requires_options=...)`

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `option_and_param_rules`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Allow Click options to declare required sibling parameters that must be supplied whenever the option is passed on the command line.

## Behavioral Requirements

- Accept `requires_options: cabc.Sequence[str] = ` on `click.Option.__init__` (normalizing a bare `str` or sequence into a `tuple[str, ...]` stored on `self.requires_options`).
- During `Command.parse_args` (when `ctx.resilient_parsing` is False), if an option with `requires_options` was passed on the command line (`ParameterSource.COMMANDLINE`), verify each named dependency parameter was supplied via `COMMANDLINE`, `ENVIRONMENT`, or a truthy resolved value.
- Raise `click.UsageError` (exit code 2) formatted as `"Option '<opt>' requires '<dep1>', '<dep2>' to also be provided."` using each missing dependency's primary CLI flag (or parameter name if none).
- Do not raise when the dependent option itself was not explicitly passed on the command line.
- Show `[requires: <dep1>, <dep2>]` in `--help` via `Option.get_help_extra` (`OptionHelpExtra` key `requires_options`) and `Option.get_help_record`.
- Include `"requires_options": list(self.requires_options)` in `Option.to_info_dict` only when non-empty.

## Public API Contracts & Output Details

- click.core.Option.__init__(..., requires_options: cabc.Sequence[str] = , **attrs)
- click.core.Option.to_info_dict(self) -> dict[str, t.Any]
- click.core.Option.get_help_extra(self, ctx: Context) -> types.OptionHelpExtra
- click.core.Command.parse_args(self, ctx: Context, args: list[str]) -> list[str]

## Public API Surface

### `click.core.Command` (updated class)

```python
class Command
```

Commands are the basic building block of command line interfaces in
Click.  A basic command handles command line parsing and might dispatch
more parsing to commands nested below it.

### `click.core.Command.parse_args` (updated method)

```python
def parse_args(self, ctx: Context, args: list[str]) -> list[str]
```

### `click.core.Option` (updated class)

```python
class Option
```

Options are usually optional values on the command line and
have some extra features that arguments don't have.

### `click.core.Option.__init__` (updated method)

```python
def __init__(self, param_decls: cabc.Sequence[str] | None=None, show_default: bool | str | None=None, prompt: bool | str=False, confirmation_prompt: bool | str=False, prompt_required: bool=True, hide_input: bool=False, is_flag: bool | None=None, flag_value: t.Any=UNSET, multiple: bool=False, count: bool=False, allow_from_autoenv: bool=True, type: types.ParamType[t.Any] | t.Any | None=None, help: str | None=None, hidden: bool=False, show_choices: bool=True, show_envvar: bool=False, deprecated: bool | str=False, requires_options: cabc.Sequence[str]=, **attrs: t.Any) -> None
```

### `click.core.Option.to_info_dict` (updated method)

```python
def to_info_dict(self) -> dict[str, t.Any]
```

### `click.core.Option.get_help_record` (updated method)

```python
def get_help_record(self, ctx: Context) -> tuple[str, str] | None
```

### `click.core.Option.get_help_extra` (updated method)

```python
def get_help_extra(self, ctx: Context) -> types.OptionHelpExtra
```

### `click.types.OptionHelpExtra` (updated class)

```python
class OptionHelpExtra
```

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/core.py`, `/app/src/click/types.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
