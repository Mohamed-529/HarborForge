# Feature Request: Add machine-readable `--help-json` option via `Context(help_json_option_names=...)`

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `formatting_and_output_layout`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Enable Click commands and groups to emit deterministic JSON CLI schemas via configurable eager JSON help flags inherited through Context.

## Behavioral Requirements

- Accept `help_json_option_names: cabc.Sequence[str] | None = None` in `click.Context.__init__` (defaulting to parent's value if present, else ``), configurable via `context_settings={'help_json_option_names': ['--help-json']}`.
- Add `Command.get_help_json_option_names(ctx)` and `Command.get_help_json_option(ctx)` (and attach the option in `Command.get_params(ctx)`), dropping any flag names already claimed by user-defined parameters and respecting `add_help_option=False`.
- Add `click.decorators.help_json_option(*param_decls, **kwargs)` producing an eager, non-exposed flag option with help text `"Show the help as JSON and exit."`.
- When invoked (and `ctx.resilient_parsing` is False), serialize `ctx.to_info_dict` via `json.dumps(..., indent=2, default=str)`, print it with `echo(..., color=ctx.color)`, and exit with code 0.
- Leave standard commands untouched when `help_json_option_names` is empty (default).

## Public API Contracts & Output Details

- click.core.Context.__init__(..., help_json_option_names: cabc.Sequence[str] | None = None, ...)
- click.core.Command.get_help_json_option_names(self, ctx: Context) -> list[str]
- click.core.Command.get_help_json_option(self, ctx: Context) -> Option | None
- click.decorators.help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]

## Public API Surface

### `click.core.Context` (updated class)

```python
class Context
```

The context is a special internal object that holds state relevant
for the script execution at every single level.  It's normally invisible
to commands unless they opt-in to getting access to it.

### `click.core.Context.__init__` (updated method)

```python
def __init__(self, command: Command, parent: Context | None=None, info_name: str | None=None, obj: t.Any | None=None, auto_envvar_prefix: str | None=None, default_map: cabc.MutableMapping[str, t.Any] | None=None, terminal_width: int | None=None, max_content_width: int | None=None, resilient_parsing: bool=False, allow_extra_args: bool | None=None, allow_interspersed_args: bool | None=None, ignore_unknown_options: bool | None=None, help_option_names: list[str] | None=None, help_json_option_names: cabc.Sequence[str] | None=None, token_normalize_func: t.Callable[[str], str] | None=None, color: bool | None=None, show_default: bool | None=None) -> None
```

### `click.core.Command` (updated class)

```python
class Command
```

Commands are the basic building block of command line interfaces in
Click.  A basic command handles command line parsing and might dispatch
more parsing to commands nested below it.

### `click.core.Command.__init__` (updated method)

```python
def __init__(self, name: str | None, context_settings: cabc.MutableMapping[str, t.Any] | None=None, callback: t.Callable[..., t.Any] | None=None, params: list[Parameter] | None=None, help: str | None=None, epilog: str | None=None, short_help: str | None=None, options_metavar: str | None='[OPTIONS]', add_help_option: bool=True, no_args_is_help: bool=False, hidden: bool=False, deprecated: bool | str=False) -> None
```

### `click.core.Command.get_params` (updated method)

```python
def get_params(self, ctx: Context) -> list[Parameter]
```

### `click.core.Command.get_help_json_option_names` (new method)

```python
def get_help_json_option_names(self, ctx: Context) -> list[str]
```

Returns the names for the JSON help option, omitting colliding names.

### `click.core.Command.get_help_json_option` (new method)

```python
def get_help_json_option(self, ctx: Context) -> Option | None
```

Returns the eager `--help-json` option object when configured on Context.

### `click.decorators.help_json_option` (new function)

```python
def help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]
```

Pre-configured eager option that prints `ctx.to_info_dict` as JSON and exits.

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/core.py`, `/app/src/click/decorators.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
