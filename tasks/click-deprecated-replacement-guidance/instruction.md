# Feature Request: Add structured `replacement` guidance for deprecated commands and parameters

## Overview

You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` (installed in editable mode in the active Python environment). Implement this feature cleanly (archetype: `validation_and_type_ux`) while preserving full backward compatibility with existing Click APIs, help formatting, and `to_info_dict` defaults.

## Problem Statement

Extend Click's deprecation UX on Command and Parameter with a `replacement` parameter that appends migration guidance to warnings, help pages, and info dicts.

## Behavioral Requirements

- Accept `replacement: str | None = None` on `click.Command.__init__` and `click.Parameter.__init__` (inherited by `Option` and `Argument`) and store it on `self.replacement`.
- When `deprecated` is truthy and `replacement` is provided, format help labels as `(DEPRECATED: Use '<replacement>' instead.)` when `deprecated=True`, or `(DEPRECATED: <reason> Use '<replacement>' instead.)` when `deprecated` is a custom string.
- When a deprecated command or parameter with `replacement` is invoked, append `Use '<replacement>' instead.` to the `DeprecationWarning` stderr message.
- Preserve existing `(DEPRECATED)` formatting unchanged when `replacement` is None.
- Expose `"replacement": self.replacement` in `Command.to_info_dict(ctx)` and `Parameter.to_info_dict` only when `self.replacement is not None`.

## Public API Contracts & Output Details

- click.core.Command.__init__(..., deprecated: bool | str = False, replacement: str | None = None)
- click.core.Parameter.__init__(..., deprecated: bool | str = False, help: str | None = None, replacement: str | None = None)
- click.core.Command.to_info_dict(self, ctx: Context) -> dict[str, t.Any]
- click.core.Parameter.to_info_dict(self) -> dict[str, t.Any]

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
def __init__(self, name: str | None, context_settings: cabc.MutableMapping[str, t.Any] | None=None, callback: t.Callable[..., t.Any] | None=None, params: list[Parameter] | None=None, help: str | None=None, epilog: str | None=None, short_help: str | None=None, options_metavar: str | None='[OPTIONS]', add_help_option: bool=True, no_args_is_help: bool=False, hidden: bool=False, deprecated: bool | str=False, replacement: str | None=None) -> None
```

### `click.core.Command.to_info_dict` (updated method)

```python
def to_info_dict(self, ctx: Context) -> dict[str, t.Any]
```

### `click.core.Command.get_short_help_str` (updated method)

```python
def get_short_help_str(self, limit: int=45) -> str
```

Gets short help for the command or makes it by shortening the
long help string.

### `click.core.Command.format_help_text` (updated method)

```python
def format_help_text(self, ctx: Context, formatter: HelpFormatter) -> None
```

Writes the help text to the formatter if it exists.

### `click.core.Command.invoke` (updated method)

```python
def invoke(self, ctx: Context) -> t.Any
```

Given a context, this invokes the attached callback (if it exists)
in the right way.

### `click.core.Parameter` (updated class)

```python
class Parameter
```

A parameter to a command comes in two versions: they are either
`Option`\s or `Argument`\s.  Other subclasses are currently
not supported by design as some of the internals for parsing are
intentionally not finalized.

### `click.core.Parameter.__init__` (updated method)

```python
def __init__(self, param_decls: cabc.Sequence[str] | None=None, type: types.ParamType[t.Any] | t.Any | None=None, required: bool=False, default: t.Any | t.Callable[[], t.Any] | None=UNSET, callback: t.Callable[[Context, Parameter, t.Any], t.Any] | None=None, nargs: int | None=None, multiple: bool=False, metavar: str | None=None, expose_value: bool=True, is_eager: bool=False, envvar: str | cabc.Sequence[str] | None=None, shell_complete: t.Callable[[Context, Parameter, str], list[CompletionItem] | list[str]] | None=None, deprecated: bool | str=False, help: str | None=None, replacement: str | None=None) -> None
```

### `click.core.Parameter.to_info_dict` (updated method)

```python
def to_info_dict(self) -> dict[str, t.Any]
```

Gather information that could be useful for a tool generating
user-facing documentation.

Use `to_info_dict` to traverse the entire
CLI structure.

### `click.core.Parameter.handle_parse_result` (updated method)

```python
def handle_parse_result(self, ctx: Context, opts: cabc.Mapping[str, t.Any], args: list[str]) -> tuple[t.Any, list[str]]
```

Process the value produced by the parser from user input.

Always process the value through the Parameter's `type`, wherever it
comes from.

## Scope & Constraints

- Primary public module(s) involved: `/app/src/click/core.py` (you may update supporting modules under `/app/src/click/` as needed).
- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.
- Preserve default `to_info_dict` output when the new feature option/parameter is not explicitly configured.
- Verify your implementation locally with `pytest` from `/app` before finishing.

## Acceptance Criteria

- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.
- All existing `click` regression tests continue to pass without warnings.
