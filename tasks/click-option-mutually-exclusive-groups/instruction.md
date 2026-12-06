# Feature Request: Add mutually exclusive option groups via `Option(exclusive_group=...)`

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `option_and_param_rules`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Support declaring mutually exclusive option groups on Click options with CLI conflict validation, help annotations, and info-dict export.

## Behavioral Requirements

- Accept an optional `exclusive_group: str | None = None` keyword parameter on `click.Option.__init__` (usable via `@click.option(..., exclusive_group='format')`) and store it on `self.exclusive_group`.
- During `Command.parse_args`, when `ctx.resilient_parsing` is False, detect if two or more `Option` parameters belonging to the same `exclusive_group` were explicitly supplied on the command line (`ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE`).
- Raise `click.UsageError` (exit code 2) with message format `"Illegal usage: options '<opt1>' and '<opt2>' in mutually exclusive group '<group>' cannot be used together."`.
- Do NOT treat default values or environment-variable defaults as command-line conflicts when only one option in the group is explicitly passed on the CLI; options in different `exclusive_group` names must never conflict.
- Annotate help output for options with `exclusive_group` set using `[exclusive: <group>]` via `Option.get_help_extra` (`OptionHelpExtra` TypedDict key `exclusive_group`) and `Option.get_help_record`.
- Include `"exclusive_group": self.exclusive_group` in `Option.to_info_dict` only when `self.exclusive_group is not None` so existing `to_info_dict` snapshots remain backward-compatible.

## Public API Contracts & Output Details

- click.core.Option.__init__(..., exclusive_group: str | None = None, **attrs)
- click.core.Option.to_info_dict(self) -> dict[str, t.Any]
- click.core.Option.get_help_extra(self, ctx: Context) -> types.OptionHelpExtra
- click.core.Option.get_help_record(self, ctx: Context) -> tuple[str, str] | None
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
def __init__(self, param_decls: cabc.Sequence[str] | None=None, show_default: bool | str | None=None, prompt: bool | str=False, confirmation_prompt: bool | str=False, prompt_required: bool=True, hide_input: bool=False, is_flag: bool | None=None, flag_value: t.Any=UNSET, multiple: bool=False, count: bool=False, allow_from_autoenv: bool=True, type: types.ParamType[t.Any] | t.Any | None=None, help: str | None=None, hidden: bool=False, show_choices: bool=True, show_envvar: bool=False, deprecated: bool | str=False, exclusive_group: str | None=None, **attrs: t.Any) -> None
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
