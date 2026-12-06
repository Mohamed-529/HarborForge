# Feature Request: Add default subcommand fallback via `Group(default_command=...)`

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `parser_and_group_rules`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Allow a Click Group to dispatch automatically to a designated default subcommand when invoked without a matching subcommand name.

## Behavioral Requirements

- Accept `default_command: str | None = None` on `click.Group.__init__` (usable via `@click.group(default_command='run')`) and store it on `self.default_command`.
- When `no_args_is_help` is not explicitly specified and `default_command` is set, default `no_args_is_help` to `False` so invoking the group with no arguments dispatches to `default_command` instead of printing help.
- In `Group.invoke`, when no subcommand args were parsed (`not ctx._protected_args`) and `self.default_command` is set, dispatch to `self.default_command`.
- In `Group.resolve_command`, when the first token does not match any registered subcommand and `self.default_command` resolves to a valid registered command, return `(self.default_command, default_cmd, args)` so all tokens are forwarded to the default subcommand.
- Keep explicit subcommand dispatch and `--help` on the group working normally; if `self.default_command` names a nonexistent subcommand, raise `NoSuchCommand` (exit code 2).
- Include `"default_command": self.default_command` in `Group.to_info_dict(ctx)` only when `self.default_command is not None`.

## Public API Contracts & Output Details

- click.core.Group.__init__(..., default_command: str | None = None, **kwargs)
- click.core.Group.to_info_dict(self, ctx: Context) -> dict[str, t.Any]
- click.core.Group.invoke(self, ctx: Context) -> t.Any
- click.core.Group.resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]

## Public API Surface

### `click.core.Group` (updated class)

```python
class Group
```

A group is a command that nests other commands (or more groups).

### `click.core.Group.__init__` (updated method)

```python
def __init__(self, name: str | None=None, commands: cabc.MutableMapping[str, Command] | cabc.Sequence[Command] | None=None, invoke_without_command: bool=False, no_args_is_help: bool | None=None, subcommand_metavar: str | None=None, chain: bool=False, result_callback: t.Callable[..., t.Any] | None=None, default_command: str | None=None, **kwargs: t.Any) -> None
```

### `click.core.Group.to_info_dict` (updated method)

```python
def to_info_dict(self, ctx: Context) -> dict[str, t.Any]
```

### `click.core.Group.invoke` (updated method)

```python
def invoke(self, ctx: Context) -> t.Any
```

### `click.core.Group.resolve_command` (updated method)

```python
def resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]
```

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/core.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
