# Feature Request: Add subcommand aliases to `Command` and `Group` dispatch & help output

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `parser_and_group_rules`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Support declaring subcommand aliases on Click commands with Group alias resolution, canonical command naming, and formatted help display.

## Behavioral Requirements

- Accept `aliases: cabc.Sequence[str] = ` in `click.Command.__init__` (accessible through `@group.command(aliases=[...])`) and store it as `self.aliases: tuple[str, ...]`.
- Update `Group.get_command(ctx, cmd_name)` so primary command names in `self.commands` match first, falling back to any registered command whose `aliases` contains `cmd_name`.
- Update `Group.resolve_command(ctx, args)` so resolving an alias returns the canonical command name (`cmd.name or cmd_name`), keeping `ctx.invoked_subcommand` consistent.
- Keep `Group.list_commands(ctx)` returning only canonical command names (no duplicate alias entries).
- Update `Group.format_commands(ctx, formatter)` to render aliases inline in `--help` as `<command> (<alias1>, <alias2>)` when a command defines aliases.
- Include `"aliases": list(self.aliases)` in `Command.to_info_dict(ctx)` only when `self.aliases` is non-empty.

## Public API Contracts & Output Details

- click.core.Command.__init__(..., aliases: cabc.Sequence[str] = )
- click.core.Command.to_info_dict(self, ctx: Context) -> dict[str, t.Any]
- click.core.Group.get_command(self, ctx: Context, cmd_name: str) -> Command | None
- click.core.Group.resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]
- click.core.Group.format_commands(self, ctx: Context, formatter: HelpFormatter) -> None

## Public API Surface

### `click.core.Command` (updated class)

```python
class Command
```

Commands are the basic building block of command line interfaces in
Click.  A basic command handles command line parsing and might dispatch
more parsing to commands nested below it.

### `click.core.Command.__init__` (updated method)

```python
def __init__(self, name: str | None, context_settings: cabc.MutableMapping[str, t.Any] | None=None, callback: t.Callable[..., t.Any] | None=None, params: list[Parameter] | None=None, help: str | None=None, epilog: str | None=None, short_help: str | None=None, options_metavar: str | None='[OPTIONS]', add_help_option: bool=True, no_args_is_help: bool=False, hidden: bool=False, deprecated: bool | str=False, aliases: cabc.Sequence[str]=) -> None
```

### `click.core.Command.to_info_dict` (updated method)

```python
def to_info_dict(self, ctx: Context) -> dict[str, t.Any]
```

### `click.core.Group` (updated class)

```python
class Group
```

A group is a command that nests other commands (or more groups).

### `click.core.Group.get_command` (updated method)

```python
def get_command(self, ctx: Context, cmd_name: str) -> Command | None
```

Given a context and a command name, this returns a `Command`
object if it exists or returns `None`.

### `click.core.Group.format_commands` (updated method)

```python
def format_commands(self, ctx: Context, formatter: HelpFormatter) -> None
```

Extra format methods for multi methods that adds all the commands
after the options.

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
