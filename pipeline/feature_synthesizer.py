"""AST-Guided Novel Feature Synthesizer for pallets/click@8.5.1.

Synthesizes 8 substantively distinct, brand-new feature-development tasks that
DO NOT exist upstream in pallets/click (neither at release 8.5.1 nor on main),
strictly adhering to the Innodata AI Hackathon Track 1 specification:
  - Feature-development tasks ONLY (zero bug-fix tasks, zero upstream commits).
  - Every task starts from the single verified release commit `8.5.1`
    (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).
  - Balanced across 4 behavioral archetypes (2 tasks per archetype):
      1. `option_and_param_rules`        — Option mutual exclusion & dependency rules
      2. `parser_and_group_rules`        — Group command aliases & default subcommand dispatch
      3. `validation_and_type_ux`        — RegexParamType & deprecation replacement guidance
      4. `formatting_and_output_layout`  — Machine-readable `--help-json` & CliRunner JSON result
  - Generates exact unified diffs programmatically against the 8.5.1 AST,
    verifies upstream non-existence, and pairs every task with SWE-bench-style
    `fail_to_pass` feature tests and AST-discovered `pass_to_pass` regression tests.
"""

from __future__ import annotations

import ast
import difflib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import git

ARCHETYPES = (
    "option_and_param_rules",
    "parser_and_group_rules",
    "validation_and_type_ux",
    "formatting_and_output_layout",
)


@dataclass
class SynthesizedFeature:
    """Complete synthesized novel feature task rooted at a single pinned baseline commit."""

    task_slug: str
    title: str
    archetype: str
    summary: str
    upstream_probe_symbols: list[str]
    target_files: list[str]
    regression_test_files: list[str]
    behavioral_requirements: list[str]
    public_api_notes: list[str]
    patched_sources: dict[str, str]
    unified_diff: str
    test_outputs_code: str
    fail_to_pass_tests: list[str]
    pass_to_pass_tests: list[str]
    upstream_absent_verified: bool = True


def _replace_once(src: str, old: str, new: str, label: str) -> str:
    if old not in src:
        raise RuntimeError(f"AST anchor not found for {label}: {old[:80]!r}")
    if src.count(old) != 1:
        raise RuntimeError(f"Ambiguous AST anchor ({src.count(old)} matches) for {label}")
    return src.replace(old, new, 1)


def _make_unified_diff(before_map: dict[str, str], after_map: dict[str, str]) -> str:
    """Compute a clean git-apply-compatible unified diff across all modified files."""
    chunks: list[str] = []
    for rel_path in sorted(after_map):
        before_lines = before_map[rel_path].splitlines(keepends=True)
        after_lines = after_map[rel_path].splitlines(keepends=True)
        if before_lines == after_lines:
            continue
        diff_lines = list(
            difflib.unified_diff(
                before_lines,
                after_lines,
                fromfile=f"a/{rel_path}",
                tofile=f"b/{rel_path}",
                n=3,
            )
        )
        chunks.append(f"diff --git a/{rel_path} b/{rel_path}\n" + "".join(diff_lines))
    patch = "".join(chunks)
    if patch and not patch.endswith("\n"):
        patch += "\n"
    return patch


def _read_blob(commit: git.Commit, path: str) -> str:
    return (commit.tree / path).data_stream.read().decode("utf-8")


def _extract_test_node_ids(test_code: str, prefix: str = "/tests/test_outputs.py") -> list[str]:
    tree = ast.parse(test_code)
    return [
        f"{prefix}::{node.name}"
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("test_")
    ]


def _discover_pass_to_pass_tests(
    base_commit: git.Commit,
    test_files: list[str],
    max_per_file: int = 5,
) -> list[str]:
    """Use Python AST to discover real, deterministic existing Click regression tests at 8.5.1."""
    # Prefer pure, OS-independent unit tests that do not require external binaries or tty mocks
    skip_keywords = ("pager", "edit", "launch", "win", "tty", "colorama", "isolated", "echo_stdin", "getchar", "prompt")
    node_ids: list[str] = []
    for rel in test_files:
        try:
            src = _read_blob(base_commit, rel)
        except KeyError:
            continue
        tree = ast.parse(src)
        picked = 0
        for node in tree.body:
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                continue
            low = node.name.lower()
            if any(k in low for k in skip_keywords):
                continue
            # Keep tests using only simple runner/monkeypatch/no-arg fixtures
            arg_names = {a.arg for a in node.args.args}
            # Collect parametrized arg names
            param_names: set[str] = set()
            has_skip_dec = False
            for dec in node.decorator_list:
                d_str = ast.unparse(dec)
                if "skip" in d_str or "xfail" in d_str:
                    has_skip_dec = True
                if "parametrize" in d_str and isinstance(dec, ast.Call) and dec.args:
                    a0 = dec.args[0]
                    if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                        param_names.update(x.strip() for x in a0.value.split(",") if x.strip())
                    elif isinstance(a0, (ast.Tuple, ast.List)):
                        for e in a0.elts:
                            if isinstance(e, ast.Constant) and isinstance(e.value, str):
                                param_names.add(e.value.strip())
            if has_skip_dec:
                continue
            fixtures = arg_names - param_names
            if not fixtures.issubset({"runner"}):
                continue
            node_ids.append(f"/app/{rel}::{node.name}")
            picked += 1
            if picked >= max_per_file:
                break
    return node_ids


# ─────────────────────────────────────────────────────────────────────────────
# Feature 1: Option Mutually Exclusive Groups (option_and_param_rules — hard)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_exclusive_groups(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    types_before = _read_blob(base_commit, "src/click/types.py")

    core_after = core_before
    core_after = _replace_once(
        core_after,
        """        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,""",
        """        show_envvar: bool = False,
        deprecated: bool | str = False,
        exclusive_group: str | None = None,
        **attrs: t.Any,""",
        "exclusive_group Option.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        self.show_choices = show_choices
        self.show_envvar = show_envvar""",
        """        self.show_choices = show_choices
        self.show_envvar = show_envvar
        self.exclusive_group = exclusive_group""",
        "exclusive_group Option.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """            count=self.count,
            hidden=self.hidden,
        )
        return info_dict""",
        """            count=self.count,
            hidden=self.hidden,
        )
        if self.exclusive_group is not None:
            info_dict["exclusive_group"] = self.exclusive_group
        return info_dict""",
        "exclusive_group Option.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """        if "required" in extra:
            extra_items.append(_(extra["required"]))

        if extra_items:""",
        """        if "required" in extra:
            extra_items.append(_(extra["required"]))
        if "exclusive_group" in extra:
            extra_items.append(
                _("exclusive: {group}").format(group=extra["exclusive_group"])
            )

        if extra_items:""",
        "exclusive_group Option.get_help_record",
    )
    core_after = _replace_once(
        core_after,
        """        if self.required:
            extra["required"] = "required"

        return extra""",
        """        if self.required:
            extra["required"] = "required"

        if self.exclusive_group is not None:
            extra["exclusive_group"] = self.exclusive_group

        return extra""",
        "exclusive_group Option.get_help_extra",
    )
    core_after = _replace_once(
        core_after,
        """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:""",
        """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if not ctx.resilient_parsing:
            seen_exclusive: dict[str, list[Option]] = {}
            for param in self.get_params(ctx):
                if (
                    isinstance(param, Option)
                    and param.exclusive_group is not None
                    and param.name is not None
                    and ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE
                ):
                    seen_exclusive.setdefault(param.exclusive_group, []).append(param)
            for group_name, group_opts in seen_exclusive.items():
                if len(group_opts) > 1:
                    opt_names = " and ".join(
                        f"'{o.opts[0] if o.opts else o.name}'" for o in group_opts
                    )
                    raise UsageError(
                        f"Illegal usage: options {opt_names} in mutually exclusive "
                        f"group '{group_name}' cannot be used together.",
                        ctx=ctx,
                    )

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:""",
        "exclusive_group Command.parse_args validation",
    )

    types_after = _replace_once(
        types_before,
        """class OptionHelpExtra(t.TypedDict, total=False):
    envvars: tuple[str, ...]
    default: str
    range: str
    required: str""",
        """class OptionHelpExtra(t.TypedDict, total=False):
    envvars: tuple[str, ...]
    default: str
    range: str
    required: str
    exclusive_group: str""",
        "exclusive_group OptionHelpExtra",
    )

    test_code = '''"""Feature verification tests for mutually exclusive option groups."""

from __future__ import annotations

import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_exclusive_group_rejects_conflicting_cli_options(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, exclusive_group="format")
    @click.option("--yaml", "as_yaml", is_flag=True, exclusive_group="format")
    def export(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    res = runner.invoke(export, ["--json", "--yaml"])
    assert res.exit_code == 2
    assert "mutually exclusive group 'format'" in res.output
    assert "--json" in res.output
    assert "--yaml" in res.output


def test_exclusive_group_allows_single_option_or_none(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, exclusive_group="format")
    @click.option("--yaml", "as_yaml", is_flag=True, exclusive_group="format")
    def export(as_json, as_yaml):
        click.echo(f"json={as_json},yaml={as_yaml}")

    res_none = runner.invoke(export, [])
    assert res_none.exit_code == 0
    assert res_none.output == "json=False,yaml=False\\n"

    res_one = runner.invoke(export, ["--json"])
    assert res_one.exit_code == 0
    assert res_one.output == "json=True,yaml=False\\n"


def test_exclusive_group_ignores_default_values(runner):
    @click.command()
    @click.option("--host", default="localhost", exclusive_group="target")
    @click.option("--socket", default=None, exclusive_group="target")
    def connect(host, socket):
        click.echo(f"host={host},socket={socket}")

    # Default on --host must not conflict with explicitly passed --socket
    res = runner.invoke(connect, ["--socket", "/tmp/app.sock"])
    assert res.exit_code == 0
    assert res.output == "host=localhost,socket=/tmp/app.sock\\n"

    # Passing both explicitly on CLI must fail
    res_both = runner.invoke(connect, ["--host", "127.0.0.1", "--socket", "/tmp/app.sock"])
    assert res_both.exit_code == 2
    assert "mutually exclusive group 'target'" in res_both.output


def test_different_exclusive_groups_do_not_conflict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, exclusive_group="format")
    @click.option("--quiet", is_flag=True, exclusive_group="verbosity")
    def cli(as_json, quiet):
        click.echo(f"json={as_json},quiet={quiet}")

    res = runner.invoke(cli, ["--json", "--quiet"])
    assert res.exit_code == 0
    assert res.output == "json=True,quiet=True\\n"


def test_exclusive_group_help_and_info_dict(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, help="JSON output.", exclusive_group="format")
    @click.option("--plain", is_flag=True, help="Plain text.")
    def cli(as_json, plain):
        pass

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "[exclusive: format]" in res.output

    opt_json = cli.params[0]
    opt_plain = cli.params[1]
    assert opt_json.to_info_dict()["exclusive_group"] == "format"
    assert "exclusive_group" not in opt_plain.to_info_dict()
'''

    before_map = {"src/click/core.py": core_before, "src/click/types.py": types_before}
    after_map = {"src/click/core.py": core_after, "src/click/types.py": types_after}
    return SynthesizedFeature(
        task_slug="click-option-mutually-exclusive-groups",
        title="Add mutually exclusive option groups via `Option(exclusive_group=...)`",
        archetype="option_and_param_rules",
        summary="Support declaring mutually exclusive option groups on Click options with CLI conflict validation, help annotations, and info-dict export.",
        upstream_probe_symbols=["exclusive_group"],
        target_files=["src/click/core.py", "src/click/types.py"],
        regression_test_files=["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept an optional `exclusive_group: str | None = None` keyword parameter on `click.Option.__init__` (usable via `@click.option(..., exclusive_group='format')`) and store it on `self.exclusive_group`.",
            "During `Command.parse_args`, when `ctx.resilient_parsing` is False, detect if two or more `Option` parameters belonging to the same `exclusive_group` were explicitly supplied on the command line (`ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE`).",
            "Raise `click.UsageError` (exit code 2) with message format `\"Illegal usage: options '<opt1>' and '<opt2>' in mutually exclusive group '<group>' cannot be used together.\"`.",
            "Do NOT treat default values or environment-variable defaults as command-line conflicts when only one option in the group is explicitly passed on the CLI; options in different `exclusive_group` names must never conflict.",
            "Annotate help output for options with `exclusive_group` set using `[exclusive: <group>]` via `Option.get_help_extra` (`OptionHelpExtra` TypedDict key `exclusive_group`) and `Option.get_help_record`.",
            "Include `\"exclusive_group\": self.exclusive_group` in `Option.to_info_dict()` only when `self.exclusive_group is not None` so existing `to_info_dict` snapshots remain backward-compatible.",
        ],
        public_api_notes=[
            "click.core.Option.__init__(..., exclusive_group: str | None = None, **attrs)",
            "click.core.Option.to_info_dict(self) -> dict[str, t.Any]",
            "click.core.Option.get_help_extra(self, ctx: Context) -> types.OptionHelpExtra",
            "click.core.Option.get_help_record(self, ctx: Context) -> tuple[str, str] | None",
            "click.core.Command.parse_args(self, ctx: Context, args: list[str]) -> list[str]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 2: Option Co-Requirement Dependencies (option_and_param_rules — medium)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_requires_options(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    types_before = _read_blob(base_commit, "src/click/types.py")

    core_after = core_before
    core_after = _replace_once(
        core_after,
        """        show_envvar: bool = False,
        deprecated: bool | str = False,
        **attrs: t.Any,""",
        """        show_envvar: bool = False,
        deprecated: bool | str = False,
        requires_options: cabc.Sequence[str] = (),
        **attrs: t.Any,""",
        "requires_options Option.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        self.show_choices = show_choices
        self.show_envvar = show_envvar""",
        """        self.show_choices = show_choices
        self.show_envvar = show_envvar
        self.requires_options: tuple[str, ...] = (
            (requires_options,)
            if isinstance(requires_options, str)
            else tuple(requires_options)
        )""",
        "requires_options Option.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """            count=self.count,
            hidden=self.hidden,
        )
        return info_dict""",
        """            count=self.count,
            hidden=self.hidden,
        )
        if self.requires_options:
            info_dict["requires_options"] = list(self.requires_options)
        return info_dict""",
        "requires_options Option.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """        if "required" in extra:
            extra_items.append(_(extra["required"]))

        if extra_items:""",
        """        if "required" in extra:
            extra_items.append(_(extra["required"]))
        if "requires_options" in extra:
            extra_items.append(
                _("requires: {deps}").format(deps=", ".join(extra["requires_options"]))
            )

        if extra_items:""",
        "requires_options Option.get_help_record",
    )
    core_after = _replace_once(
        core_after,
        """        if self.required:
            extra["required"] = "required"

        return extra""",
        """        if self.required:
            extra["required"] = "required"

        if self.requires_options:
            extra["requires_options"] = self.requires_options

        return extra""",
        "requires_options Option.get_help_extra",
    )
    core_after = _replace_once(
        core_after,
        """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:""",
        """        for name, value in ctx.params.items():
            if value is UNSET:
                ctx.params[name] = None

        if not ctx.resilient_parsing:
            all_params = self.get_params(ctx)
            params_by_name = {p.name: p for p in all_params if p.name is not None}
            for param in all_params:
                if (
                    isinstance(param, Option)
                    and param.requires_options
                    and param.name is not None
                    and ctx.get_parameter_source(param.name) == ParameterSource.COMMANDLINE
                ):
                    missing_deps: list[str] = []
                    for dep_name in param.requires_options:
                        dep_src = ctx.get_parameter_source(dep_name)
                        dep_val = ctx.params.get(dep_name)
                        if dep_src not in (
                            ParameterSource.COMMANDLINE,
                            ParameterSource.ENVIRONMENT,
                        ) and not dep_val:
                            dep_param = params_by_name.get(dep_name)
                            label = (
                                dep_param.opts[0]
                                if dep_param is not None and dep_param.opts
                                else dep_name
                            )
                            missing_deps.append(label)
                    if missing_deps:
                        opt_label = param.opts[0] if param.opts else param.name
                        deps_fmt = ", ".join(f"'{d}'" for d in missing_deps)
                        raise UsageError(
                            f"Option '{opt_label}' requires {deps_fmt} to also be provided.",
                            ctx=ctx,
                        )

        if args and not ctx.allow_extra_args and not ctx.resilient_parsing:""",
        "requires_options Command.parse_args check",
    )

    types_after = _replace_once(
        types_before,
        """class OptionHelpExtra(t.TypedDict, total=False):
    envvars: tuple[str, ...]
    default: str
    range: str
    required: str""",
        """class OptionHelpExtra(t.TypedDict, total=False):
    envvars: tuple[str, ...]
    default: str
    range: str
    required: str
    requires_options: tuple[str, ...]""",
        "requires_options OptionHelpExtra",
    )

    test_code = '''"""Feature verification tests for Option(requires_options=...) dependency rules."""

from __future__ import annotations

import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_requires_options_fails_when_dependency_missing(runner):
    @click.command()
    @click.option("--tls-cert", requires_options=["tls_key"])
    @click.option("--tls-key")
    def serve(tls_cert, tls_key):
        click.echo(f"{tls_cert}:{tls_key}")

    res = runner.invoke(serve, ["--tls-cert", "cert.pem"])
    assert res.exit_code == 2
    assert "Option '--tls-cert' requires '--tls-key' to also be provided." in res.output


def test_requires_options_passes_when_dependency_supplied_via_cli_or_env(runner):
    @click.command()
    @click.option("--tls-cert", requires_options=["tls_key"])
    @click.option("--tls-key", envvar="APP_TLS_KEY")
    def serve(tls_cert, tls_key):
        click.echo(f"{tls_cert}:{tls_key}")

    res_cli = runner.invoke(serve, ["--tls-cert", "cert.pem", "--tls-key", "key.pem"])
    assert res_cli.exit_code == 0
    assert res_cli.output == "cert.pem:key.pem\\n"

    res_env = runner.invoke(serve, ["--tls-cert", "cert.pem"], env={"APP_TLS_KEY": "env.pem"})
    assert res_env.exit_code == 0
    assert res_env.output == "cert.pem:env.pem\\n"


def test_requires_options_inactive_when_parent_option_not_passed(runner):
    @click.command()
    @click.option("--tls-cert", requires_options=["tls_key"])
    @click.option("--tls-key")
    def serve(tls_cert, tls_key):
        click.echo("plain")

    res = runner.invoke(serve, [])
    assert res.exit_code == 0
    assert res.output == "plain\\n"


def test_requires_options_multiple_dependencies_and_string_shorthand(runner):
    @click.command()
    @click.option("--auth", is_flag=True, requires_options=("user", "token"))
    @click.option("--user")
    @click.option("--token")
    def login(auth, user, token):
        click.echo(f"{user}:{token}")

    res_missing = runner.invoke(login, ["--auth", "--user", "alice"])
    assert res_missing.exit_code == 2
    assert "'--token'" in res_missing.output
    assert "'--user'" not in res_missing.output

    res_ok = runner.invoke(login, ["--auth", "--user", "alice", "--token", "secret"])
    assert res_ok.exit_code == 0
    assert res_ok.output == "alice:secret\\n"


def test_requires_options_help_annotation_and_info_dict(runner):
    @click.command()
    @click.option("--tls-cert", help="Certificate path.", requires_options=["tls_key"])
    @click.option("--tls-key", help="Private key path.")
    def serve(tls_cert, tls_key):
        pass

    res = runner.invoke(serve, ["--help"])
    assert res.exit_code == 0
    assert "[requires: tls_key]" in res.output

    assert serve.params[0].to_info_dict()["requires_options"] == ["tls_key"]
    assert "requires_options" not in serve.params[1].to_info_dict()
'''

    before_map = {"src/click/core.py": core_before, "src/click/types.py": types_before}
    after_map = {"src/click/core.py": core_after, "src/click/types.py": types_after}
    return SynthesizedFeature(
        task_slug="click-option-requires-dependencies",
        title="Add declarative option dependencies via `Option(requires_options=...)`",
        archetype="option_and_param_rules",
        summary="Allow Click options to declare required sibling parameters that must be supplied whenever the option is passed on the command line.",
        upstream_probe_symbols=["requires_options"],
        target_files=["src/click/core.py", "src/click/types.py"],
        regression_test_files=["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept `requires_options: cabc.Sequence[str] = ()` on `click.Option.__init__` (normalizing a bare `str` or sequence into a `tuple[str, ...]` stored on `self.requires_options`).",
            "During `Command.parse_args` (when `ctx.resilient_parsing` is False), if an option with `requires_options` was passed on the command line (`ParameterSource.COMMANDLINE`), verify each named dependency parameter was supplied via `COMMANDLINE`, `ENVIRONMENT`, or a truthy resolved value.",
            "Raise `click.UsageError` (exit code 2) formatted as `\"Option '<opt>' requires '<dep1>', '<dep2>' to also be provided.\"` using each missing dependency's primary CLI flag (or parameter name if none).",
            "Do not raise when the dependent option itself was not explicitly passed on the command line.",
            "Show `[requires: <dep1>, <dep2>]` in `--help` via `Option.get_help_extra` (`OptionHelpExtra` key `requires_options`) and `Option.get_help_record`.",
            "Include `\"requires_options\": list(self.requires_options)` in `Option.to_info_dict()` only when non-empty.",
        ],
        public_api_notes=[
            "click.core.Option.__init__(..., requires_options: cabc.Sequence[str] = (), **attrs)",
            "click.core.Option.to_info_dict(self) -> dict[str, t.Any]",
            "click.core.Option.get_help_extra(self, ctx: Context) -> types.OptionHelpExtra",
            "click.core.Command.parse_args(self, ctx: Context, args: list[str]) -> list[str]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 3: Group Command Aliases (parser_and_group_rules — hard)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_group_aliases(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    core_after = core_before

    core_after = _replace_once(
        core_after,
        """        hidden: bool = False,
        deprecated: bool | str = False,
    ) -> None:""",
        """        hidden: bool = False,
        deprecated: bool | str = False,
        aliases: cabc.Sequence[str] = (),
    ) -> None:""",
        "aliases Command.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        self.hidden = hidden
        self.deprecated = deprecated""",
        """        self.hidden = hidden
        self.deprecated = deprecated
        self.aliases: tuple[str, ...] = tuple(aliases)""",
        "aliases Command.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """            "hidden": self.hidden,
            "deprecated": self.deprecated,
        }""",
        """            "hidden": self.hidden,
            "deprecated": self.deprecated,
            **({"aliases": list(self.aliases)} if self.aliases else {}),
        }""",
        "aliases Command.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """    def get_command(self, ctx: Context, cmd_name: str) -> Command | None:
        \"\"\"Given a context and a command name, this returns a :class:`Command`
        object if it exists or returns ``None``.
        \"\"\"
        return self.commands.get(cmd_name)""",
        """    def get_command(self, ctx: Context, cmd_name: str) -> Command | None:
        \"\"\"Given a context and a command name, this returns a :class:`Command`
        object if it exists or returns ``None``.
        \"\"\"
        if cmd_name in self.commands:
            return self.commands[cmd_name]
        for cmd in self.commands.values():
            if cmd_name in cmd.aliases:
                return cmd
        return None""",
        "aliases Group.get_command",
    )
    core_after = _replace_once(
        core_after,
        """        if len(commands):
            limit = formatter.width - 6 - max(len(cmd[0]) for cmd in commands)

            rows = []
            for subcommand, cmd in commands:
                help = cmd.get_short_help_str(limit)
                rows.append((subcommand, help))""",
        """        if len(commands):
            display_items = [
                (
                    f"{subcommand} ({', '.join(cmd.aliases)})"
                    if cmd.aliases
                    else subcommand,
                    cmd,
                )
                for subcommand, cmd in commands
            ]
            limit = formatter.width - 6 - max(len(item[0]) for item in display_items)

            rows = []
            for label, cmd in display_items:
                help = cmd.get_short_help_str(limit)
                rows.append((label, help))""",
        "aliases Group.format_commands",
    )
    core_after = _replace_once(
        core_after,
        """        if cmd is None and not ctx.resilient_parsing:
            if _split_opt(cmd_name)[0]:
                self.parse_args(ctx, args)
            raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
        return cmd_name if cmd else None, cmd, args[1:]""",
        """        if cmd is None and not ctx.resilient_parsing:
            if _split_opt(cmd_name)[0]:
                self.parse_args(ctx, args)
            raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
        resolved_name = (cmd.name or cmd_name) if cmd is not None else None
        return resolved_name, cmd, args[1:]""",
        "aliases Group.resolve_command canonical name",
    )

    test_code = '''"""Feature verification tests for Group subcommand aliases."""

from __future__ import annotations

import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_group_dispatches_subcommand_by_alias(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    @click.argument("env")
    def deploy(env):
        click.echo(f"deploying:{env}")

    for invocation in (["deploy", "prod"], ["d", "prod"], ["dep", "prod"]):
        res = runner.invoke(cli, invocation)
        assert res.exit_code == 0
        assert res.output == "deploying:prod\\n"


def test_group_resolves_canonical_name_for_alias(runner):
    seen = {}

    @click.group()
    @click.pass_context
    def cli(ctx):
        seen["subcommand"] = ctx.invoked_subcommand

    @cli.command(aliases=["ls"])
    def list_items():
        click.echo("ok")

    res = runner.invoke(cli, ["ls"])
    assert res.exit_code == 0
    assert seen["subcommand"] == "list-items"


def test_primary_command_name_takes_precedence_over_alias(runner):
    @click.group()
    def cli():
        pass

    @cli.command(name="run", aliases=["r"])
    def run_cmd():
        click.echo("primary-run")

    @cli.command(name="other", aliases=["run"])
    def other_cmd():
        click.echo("other")

    res = runner.invoke(cli, ["run"])
    assert res.exit_code == 0
    assert res.output == "primary-run\\n"


def test_group_help_renders_aliases_and_list_commands_stays_canonical(runner):
    @click.group()
    def cli():
        pass

    @cli.command(aliases=["d", "dep"])
    def deploy():
        """Deploy the application."""

    @cli.command()
    def status():
        """Show status."""

    ctx = click.Context(cli)
    assert cli.list_commands(ctx) == ["deploy", "status"]

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "deploy (d, dep)" in res.output
    assert "Deploy the application." in res.output
    assert "status" in res.output


def test_command_to_info_dict_exposes_aliases_when_present(runner):
    @click.command(name="deploy", aliases=["d", "dep"])
    def deploy():
        pass

    @click.command(name="status")
    def status():
        pass

    assert deploy.to_info_dict(click.Context(deploy))["aliases"] == ["d", "dep"]
    assert "aliases" not in status.to_info_dict(click.Context(status))
'''

    before_map = {"src/click/core.py": core_before}
    after_map = {"src/click/core.py": core_after}
    return SynthesizedFeature(
        task_slug="click-group-command-aliases",
        title="Add subcommand aliases to `Command` and `Group` dispatch & help output",
        archetype="parser_and_group_rules",
        summary="Support declaring subcommand aliases on Click commands with Group alias resolution, canonical command naming, and formatted help display.",
        upstream_probe_symbols=["self.aliases"],
        target_files=["src/click/core.py"],
        regression_test_files=["tests/test_commands.py", "tests/test_formatting.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept `aliases: cabc.Sequence[str] = ()` in `click.Command.__init__` (accessible through `@group.command(aliases=[...])`) and store it as `self.aliases: tuple[str, ...]`.",
            "Update `Group.get_command(ctx, cmd_name)` so primary command names in `self.commands` match first, falling back to any registered command whose `aliases` contains `cmd_name`.",
            "Update `Group.resolve_command(ctx, args)` so resolving an alias returns the canonical command name (`cmd.name or cmd_name`), keeping `ctx.invoked_subcommand` consistent.",
            "Keep `Group.list_commands(ctx)` returning only canonical command names (no duplicate alias entries).",
            "Update `Group.format_commands(ctx, formatter)` to render aliases inline in `--help` as `<command> (<alias1>, <alias2>)` when a command defines aliases.",
            "Include `\"aliases\": list(self.aliases)` in `Command.to_info_dict(ctx)` only when `self.aliases` is non-empty.",
        ],
        public_api_notes=[
            "click.core.Command.__init__(..., aliases: cabc.Sequence[str] = ())",
            "click.core.Command.to_info_dict(self, ctx: Context) -> dict[str, t.Any]",
            "click.core.Group.get_command(self, ctx: Context, cmd_name: str) -> Command | None",
            "click.core.Group.resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]",
            "click.core.Group.format_commands(self, ctx: Context, formatter: HelpFormatter) -> None",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_commands.py", "tests/test_formatting.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 4: Group Default Subcommand Dispatch (parser_and_group_rules — medium)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_group_default_command(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    core_after = core_before

    core_after = _replace_once(
        core_after,
        """        chain: bool = False,
        result_callback: t.Callable[..., t.Any] | None = None,
        **kwargs: t.Any,""",
        """        chain: bool = False,
        result_callback: t.Callable[..., t.Any] | None = None,
        default_command: str | None = None,
        **kwargs: t.Any,""",
        "default_command Group.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        if no_args_is_help is None:
            no_args_is_help = not invoke_without_command

        self.no_args_is_help = no_args_is_help
        self.invoke_without_command = invoke_without_command""",
        """        self.default_command = default_command
        if no_args_is_help is None:
            no_args_is_help = not invoke_without_command and default_command is None

        self.no_args_is_help = no_args_is_help
        self.invoke_without_command = invoke_without_command""",
        "default_command Group.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """        info_dict.update(commands=commands, chain=self.chain)
        return info_dict""",
        """        info_dict.update(commands=commands, chain=self.chain)
        if self.default_command is not None:
            info_dict["default_command"] = self.default_command
        return info_dict""",
        "default_command Group.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """        if not ctx._protected_args:
            if self.invoke_without_command:
                # No subcommand was invoked, so the result callback is
                # invoked with the group return value for regular
                # groups, or an empty list for chained groups.
                with ctx:
                    rv = super().invoke(ctx)
                    return _process_result([] if self.chain else rv)
            ctx.fail(_("Missing command."))""",
        """        if not ctx._protected_args:
            if self.default_command is not None:
                ctx._protected_args = [self.default_command]
            elif self.invoke_without_command:
                # No subcommand was invoked, so the result callback is
                # invoked with the group return value for regular
                # groups, or an empty list for chained groups.
                with ctx:
                    rv = super().invoke(ctx)
                    return _process_result([] if self.chain else rv)
            else:
                ctx.fail(_("Missing command."))""",
        "default_command Group.invoke empty args",
    )
    core_after = _replace_once(
        core_after,
        """        if cmd is None and not ctx.resilient_parsing:
            if _split_opt(cmd_name)[0]:
                self.parse_args(ctx, args)
            raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
        return cmd_name if cmd else None, cmd, args[1:]""",
        """        if cmd is None and not ctx.resilient_parsing:
            if self.default_command is not None and cmd_name != self.default_command:
                default_cmd = self.get_command(ctx, self.default_command)
                if default_cmd is not None:
                    return self.default_command, default_cmd, args
            if _split_opt(cmd_name)[0]:
                self.parse_args(ctx, args)
            raise NoSuchCommand(cmd_name, possibilities=self.commands, ctx=ctx)
        return cmd_name if cmd else None, cmd, args[1:]""",
        "default_command Group.resolve_command fallback",
    )

    test_code = '''"""Feature verification tests for Group(default_command=...) dispatch."""

from __future__ import annotations

import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_default_command_runs_when_no_subcommand_given(runner):
    @click.group(default_command="run")
    def cli():
        pass

    @cli.command()
    @click.argument("target", default="all")
    def run(target):
        click.echo(f"running:{target}")

    @cli.command()
    def status():
        click.echo("status:ok")

    res_empty = runner.invoke(cli, [])
    assert res_empty.exit_code == 0
    assert res_empty.output == "running:all\\n"


def test_default_command_forwards_unmatched_positional_args(runner):
    @click.group(default_command="run")
    def cli():
        pass

    @cli.command()
    @click.argument("target")
    def run(target):
        click.echo(f"running:{target}")

    @cli.command()
    def status():
        click.echo("status:ok")

    res_arg = runner.invoke(cli, ["api-server"])
    assert res_arg.exit_code == 0
    assert res_arg.output == "running:api-server\\n"

    res_explicit = runner.invoke(cli, ["status"])
    assert res_explicit.exit_code == 0
    assert res_explicit.output == "status:ok\\n"


def test_default_command_preserves_group_help(runner):
    @click.group(default_command="run")
    def cli():
        """Main CLI."""

    @cli.command()
    def run():
        """Run default task."""

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "Main CLI." in res.output
    assert "run" in res.output


def test_invalid_default_command_raises_no_such_command(runner):
    @click.group(default_command="missing")
    def cli():
        pass

    @cli.command()
    def run():
        pass

    res = runner.invoke(cli, [])
    assert res.exit_code == 2
    assert "No such command 'missing'" in res.output


def test_default_command_in_to_info_dict(runner):
    @click.group(default_command="run")
    def cli_def():
        pass

    @click.group()
    def cli_plain():
        pass

    assert cli_def.to_info_dict(click.Context(cli_def))["default_command"] == "run"
    assert "default_command" not in cli_plain.to_info_dict(click.Context(cli_plain))
'''

    before_map = {"src/click/core.py": core_before}
    after_map = {"src/click/core.py": core_after}
    return SynthesizedFeature(
        task_slug="click-group-default-command",
        title="Add default subcommand fallback via `Group(default_command=...)`",
        archetype="parser_and_group_rules",
        summary="Allow a Click Group to dispatch automatically to a designated default subcommand when invoked without a matching subcommand name.",
        upstream_probe_symbols=["default_command"],
        target_files=["src/click/core.py"],
        regression_test_files=["tests/test_commands.py", "tests/test_basic.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept `default_command: str | None = None` on `click.Group.__init__` (usable via `@click.group(default_command='run')`) and store it on `self.default_command`.",
            "When `no_args_is_help` is not explicitly specified and `default_command` is set, default `no_args_is_help` to `False` so invoking the group with no arguments dispatches to `default_command` instead of printing help.",
            "In `Group.invoke`, when no subcommand args were parsed (`not ctx._protected_args`) and `self.default_command` is set, dispatch to `self.default_command`.",
            "In `Group.resolve_command`, when the first token does not match any registered subcommand and `self.default_command` resolves to a valid registered command, return `(self.default_command, default_cmd, args)` so all tokens are forwarded to the default subcommand.",
            "Keep explicit subcommand dispatch and `--help` on the group working normally; if `self.default_command` names a nonexistent subcommand, raise `NoSuchCommand` (exit code 2).",
            "Include `\"default_command\": self.default_command` in `Group.to_info_dict(ctx)` only when `self.default_command is not None`.",
        ],
        public_api_notes=[
            "click.core.Group.__init__(..., default_command: str | None = None, **kwargs)",
            "click.core.Group.to_info_dict(self, ctx: Context) -> dict[str, t.Any]",
            "click.core.Group.invoke(self, ctx: Context) -> t.Any",
            "click.core.Group.resolve_command(self, ctx: Context, args: list[str]) -> tuple[str | None, Command | None, list[str]]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_commands.py", "tests/test_basic.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 5: RegexParamType (validation_and_type_ux — medium)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_regex_param_type(base_commit: git.Commit) -> SynthesizedFeature:
    types_before = _read_blob(base_commit, "src/click/types.py")
    init_before = _read_blob(base_commit, "src/click/__init__.py")

    types_after = types_before
    types_after = _replace_once(
        types_after,
        """import os
import stat
import sys""",
        """import os
import re
import stat
import sys""",
        "RegexParamType import re",
    )
    types_after = _replace_once(
        types_after,
        """class UUIDParameterType(ParamType[uuid.UUID]):""",
        """class RegexParamType(ParamType[str]):
    \"\"\"The regex type validates string inputs against a regular expression.

    :param pattern: A regex pattern string or pre-compiled :class:`re.Pattern`.
    :param flags: Optional ``re`` flags used when compiling a string pattern.
    :param fullmatch: If ``True`` (default), the entire value must match the
        pattern via :func:`re.fullmatch`; otherwise :func:`re.search` is used.
    :param error_message: Optional custom failure message shown on mismatch.
    \"\"\"

    name = "regex"

    def __init__(
        self,
        pattern: str | re.Pattern[str],
        flags: int = 0,
        fullmatch: bool = True,
        error_message: str | None = None,
    ) -> None:
        if isinstance(pattern, re.Pattern):
            self.pattern = pattern
        else:
            self.pattern = re.compile(pattern, flags)
        self.fullmatch = fullmatch
        self.error_message = error_message

    def to_info_dict(self) -> dict[str, t.Any]:
        info_dict = super().to_info_dict()
        info_dict.update(
            pattern=self.pattern.pattern,
            flags=self.pattern.flags,
            fullmatch=self.fullmatch,
        )
        return info_dict

    def get_metavar(self, param: Parameter, ctx: Context) -> str | None:
        return f"REGEX({self.pattern.pattern})"

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> str:
        text = str(value)
        matcher = self.pattern.fullmatch if self.fullmatch else self.pattern.search
        if matcher(text) is None:
            msg = (
                self.error_message
                if self.error_message is not None
                else f"{text!r} does not match pattern {self.pattern.pattern!r}."
            )
            self.fail(msg, param, ctx)
        return text

    def __repr__(self) -> str:
        return f"RegexParamType({self.pattern.pattern!r})"


class UUIDParameterType(ParamType[uuid.UUID]):""",
        "RegexParamType class definition",
    )

    init_after = _replace_once(
        init_before,
        """from .types import Path as Path
from .types import STRING as STRING""",
        """from .types import Path as Path
from .types import RegexParamType as RegexParamType
from .types import STRING as STRING""",
        "RegexParamType export in __init__",
    )

    test_code = '''"""Feature verification tests for click.RegexParamType."""

from __future__ import annotations

import re
import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_regex_param_type_fullmatch_accepts_and_rejects(runner):
    @click.command()
    @click.option("--tag", type=click.RegexParamType(r"v\\d+\\.\\d+\\.\\d+"))
    def release(tag):
        click.echo(f"tag={tag}")

    ok = runner.invoke(release, ["--tag", "v1.2.3"])
    assert ok.exit_code == 0
    assert ok.output == "tag=v1.2.3\\n"

    bad = runner.invoke(release, ["--tag", "v1.2.3-extra"])
    assert bad.exit_code == 2
    assert "does not match pattern" in bad.output


def test_regex_param_type_search_mode_and_flags(runner):
    @click.command()
    @click.option(
        "--code",
        type=click.RegexParamType(r"abc-\\d+", flags=re.IGNORECASE, fullmatch=False),
    )
    def check(code):
        click.echo(code)

    res = runner.invoke(check, ["--code", "prefix-ABC-42-suffix"])
    assert res.exit_code == 0
    assert res.output == "prefix-ABC-42-suffix\\n"

    bad = runner.invoke(check, ["--code", "xyz-42"])
    assert bad.exit_code == 2


def test_regex_param_type_compiled_pattern_and_custom_error(runner):
    pat = re.compile(r"[a-z]{3}")

    @click.command()
    @click.argument(
        "env",
        type=click.RegexParamType(pat, error_message="Expected 3 lowercase letters."),
    )
    def deploy(env):
        click.echo(env)

    assert runner.invoke(deploy, ["dev"]).exit_code == 0
    bad = runner.invoke(deploy, ["PROD"])
    assert bad.exit_code == 2
    assert "Expected 3 lowercase letters." in bad.output


def test_regex_param_type_metavar_and_info_dict(runner):
    rtype = click.RegexParamType(r"\\d{4}", fullmatch=True)

    @click.command()
    @click.option("--year", type=rtype)
    def cli(year):
        pass

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert r"REGEX(\\d{4})" in res.output

    info = rtype.to_info_dict()
    assert info["name"] == "regex"
    assert info["pattern"] == r"\\d{4}"
    assert info["fullmatch"] is True
'''

    before_map = {"src/click/types.py": types_before, "src/click/__init__.py": init_before}
    after_map = {"src/click/types.py": types_after, "src/click/__init__.py": init_after}
    return SynthesizedFeature(
        task_slug="click-regex-param-type",
        title="Add `click.RegexParamType` for regular-expression parameter validation",
        archetype="validation_and_type_ux",
        summary="Introduce a built-in RegexParamType parameter type exported from click supporting fullmatch/search regex validation, custom errors, metavars, and to_info_dict.",
        upstream_probe_symbols=["RegexParamType"],
        target_files=["src/click/types.py", "src/click/__init__.py"],
        regression_test_files=["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Define `class RegexParamType(ParamType[str])` in `click.types` with `name = \"regex\"` and re-export it as `click.RegexParamType` from `click/__init__.py`.",
            "Support `__init__(self, pattern: str | re.Pattern[str], flags: int = 0, fullmatch: bool = True, error_message: str | None = None)` storing compiled `self.pattern`, `self.fullmatch`, and `self.error_message`.",
            "In `convert(self, value, param, ctx)`, convert `value` to `str` and match with `self.pattern.fullmatch` when `fullmatch=True` or `self.pattern.search` when `fullmatch=False`.",
            "On mismatch, invoke `self.fail(...)` with `self.error_message` if provided, otherwise `f\"{text!r} does not match pattern {self.pattern.pattern!r}.\"`.",
            "Implement `get_metavar(self, param, ctx)` returning `f\"REGEX({self.pattern.pattern})\"` and `to_info_dict(self)` including `pattern`, `flags`, and `fullmatch`.",
        ],
        public_api_notes=[
            "click.RegexParamType(pattern: str | re.Pattern[str], flags: int = 0, fullmatch: bool = True, error_message: str | None = None)",
            "click.types.RegexParamType.convert(self, value: t.Any, param: Parameter | None, ctx: Context | None) -> str",
            "click.types.RegexParamType.get_metavar(self, param: Parameter, ctx: Context) -> str | None",
            "click.types.RegexParamType.to_info_dict(self) -> dict[str, t.Any]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_basic.py", "tests/test_options.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 6: Deprecation Replacement Guidance (validation_and_type_ux — medium)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_deprecated_replacement(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    core_after = core_before

    core_after = _replace_once(
        core_after,
        """def _format_deprecated_label(deprecated: bool | str) -> str:
    \"\"\"Return the parenthesized deprecation label shown in help text.\"\"\"
    label = _("deprecated").upper()
    if isinstance(deprecated, str):
        return f"({label}: {deprecated})"
    return f"({label})"


def _format_deprecated_suffix(deprecated: bool | str) -> str:
    \"\"\"Return the trailing reason for a ``DeprecationWarning`` message,
    prefixed with a space, or an empty string when no reason was given.
    \"\"\"
    if isinstance(deprecated, str):
        return f" {deprecated}"
    return \"\"""",
        """def _format_deprecated_label(
    deprecated: bool | str, replacement: str | None = None
) -> str:
    \"\"\"Return the parenthesized deprecation label shown in help text.\"\"\"
    label = _("deprecated").upper()
    parts: list[str] = []
    if isinstance(deprecated, str):
        parts.append(deprecated)
    if replacement:
        parts.append(f"Use {replacement!r} instead.")
    if parts:
        return f"({label}: {' '.join(parts)})"
    return f"({label})"


def _format_deprecated_suffix(
    deprecated: bool | str, replacement: str | None = None
) -> str:
    \"\"\"Return the trailing reason for a ``DeprecationWarning`` message,
    prefixed with a space, or an empty string when no reason was given.
    \"\"\"
    parts: list[str] = []
    if isinstance(deprecated, str):
        parts.append(deprecated)
    if replacement:
        parts.append(f"Use {replacement!r} instead.")
    if parts:
        return f" {' '.join(parts)}"
    return \"\"""",
        "replacement deprecation helpers",
    )

    core_after = _replace_once(
        core_after,
        """        hidden: bool = False,
        deprecated: bool | str = False,
    ) -> None:""",
        """        hidden: bool = False,
        deprecated: bool | str = False,
        replacement: str | None = None,
    ) -> None:""",
        "replacement Command.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        self.hidden = hidden
        self.deprecated = deprecated""",
        """        self.hidden = hidden
        self.deprecated = deprecated
        self.replacement = replacement""",
        "replacement Command.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """            "hidden": self.hidden,
            "deprecated": self.deprecated,
        }""",
        """            "hidden": self.hidden,
            "deprecated": self.deprecated,
            **({"replacement": self.replacement} if self.replacement is not None else {}),
        }""",
        "replacement Command.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """        if self.deprecated:
            text = f"{text} {_format_deprecated_label(self.deprecated)}" """,
        """        if self.deprecated:
            text = f"{text} {_format_deprecated_label(self.deprecated, self.replacement)}" """,
        "replacement Command.get_short_help_str",
    ) if 'text = f"{text} {_format_deprecated_label(self.deprecated)}" ' in core_after else _replace_once(
        core_after,
        """        if self.deprecated:
            text = f"{text} {_format_deprecated_label(self.deprecated)}"\n""",
        """        if self.deprecated:
            text = f"{text} {_format_deprecated_label(self.deprecated, self.replacement)}"\n""",
        "replacement Command.get_short_help_str",
    )
    core_after = _replace_once(
        core_after,
        """        if self.deprecated:
            label = _format_deprecated_label(self.deprecated)
            text = f"{text} {label}" if text else label""",
        """        if self.deprecated:
            label = _format_deprecated_label(self.deprecated, self.replacement)
            text = f"{text} {label}" if text else label""",
        "replacement Command.format_help_text",
    )
    core_after = _replace_once(
        core_after,
        """            message = _(
                "DeprecationWarning: The command {name!r} is deprecated.{extra_message}"
            ).format(
                name=self.name,
                extra_message=_format_deprecated_suffix(self.deprecated),
            )""",
        """            message = _(
                "DeprecationWarning: The command {name!r} is deprecated.{extra_message}"
            ).format(
                name=self.name,
                extra_message=_format_deprecated_suffix(self.deprecated, self.replacement),
            )""",
        "replacement Command.invoke warning",
    )
    core_after = _replace_once(
        core_after,
        """        deprecated: bool | str = False,
        help: str | None = None,
    ) -> None:""",
        """        deprecated: bool | str = False,
        help: str | None = None,
        replacement: str | None = None,
    ) -> None:""",
        "replacement Parameter.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        self.deprecated = deprecated

        if help:
            help = inspect.cleandoc(help)

        if deprecated:
            label = _format_deprecated_label(deprecated)
            help = f"{help} {label}" if help else label""",
        """        self.deprecated = deprecated
        self.replacement = replacement

        if help:
            help = inspect.cleandoc(help)

        if deprecated:
            label = _format_deprecated_label(deprecated, replacement)
            help = f"{help} {label}" if help else label""",
        "replacement Parameter.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """            "envvar": self.envvar,
            "help": self.help,
        }""",
        """            "envvar": self.envvar,
            "help": self.help,
            **({"replacement": self.replacement} if self.replacement is not None else {}),
        }""",
        "replacement Parameter.to_info_dict",
    )
    core_after = _replace_once(
        core_after,
        """                    name=self.human_readable_name,
                    extra_message=_format_deprecated_suffix(self.deprecated),
                )""",
        """                    name=self.human_readable_name,
                    extra_message=_format_deprecated_suffix(self.deprecated, self.replacement),
                )""",
        "replacement Parameter.handle_parse_result warning",
    )

    test_code = '''"""Feature verification tests for structured deprecation replacement guidance."""

from __future__ import annotations

import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_deprecated_command_replacement_warning_and_help(runner):
    @click.group()
    def cli():
        pass

    @cli.command(deprecated=True, replacement="deploy-v2")
    def deploy():
        """Deploy legacy service."""
        click.echo("ran")

    res_run = runner.invoke(cli, ["deploy"])
    assert res_run.exit_code == 0
    assert "DeprecationWarning: The command 'deploy' is deprecated. Use 'deploy-v2' instead." in res_run.output

    res_help = runner.invoke(cli, ["deploy", "--help"])
    assert res_help.exit_code == 0
    assert "(DEPRECATED: Use 'deploy-v2' instead.)" in res_help.output

    res_group_help = runner.invoke(cli, ["--help"])
    assert res_group_help.exit_code == 0
    assert "(DEPRECATED: Use 'deploy-v2' instead.)" in res_group_help.output


def test_deprecated_option_replacement_with_custom_reason(runner):
    @click.command()
    @click.option(
        "--old-flag",
        deprecated="Will be removed in v9.",
        replacement="--new-flag",
        help="Legacy flag.",
    )
    def cli(old_flag):
        click.echo(f"val={old_flag}")

    res_run = runner.invoke(cli, ["--old-flag", "abc"])
    assert res_run.exit_code == 0
    assert "Will be removed in v9. Use '--new-flag' instead." in res_run.output

    res_help = runner.invoke(cli, ["--help"], terminal_width=120)
    assert res_help.exit_code == 0
    assert "(DEPRECATED: Will be removed in v9. Use '--new-flag' instead.)" in res_help.output


def test_deprecated_without_replacement_preserves_existing_format(runner):
    @click.command(deprecated=True, replacement=None)
    def legacy():
        click.echo("ok")

    assert legacy.replacement is None
    res = runner.invoke(legacy, ["--help"])
    assert res.exit_code == 0
    assert "(DEPRECATED)" in res.output
    assert "instead" not in res.output


def test_replacement_exposed_in_to_info_dict(runner):
    @click.command(deprecated=True, replacement="new-cmd")
    @click.option("--old", deprecated=True, replacement="--new")
    @click.option("--plain")
    def old_cmd(old, plain):
        pass

    info = old_cmd.to_info_dict(click.Context(old_cmd))
    assert info["replacement"] == "new-cmd"
    assert old_cmd.params[0].to_info_dict()["replacement"] == "--new"
    assert "replacement" not in old_cmd.params[1].to_info_dict()
'''

    before_map = {"src/click/core.py": core_before}
    after_map = {"src/click/core.py": core_after}
    return SynthesizedFeature(
        task_slug="click-deprecated-replacement-guidance",
        title="Add structured `replacement` guidance for deprecated commands and parameters",
        archetype="validation_and_type_ux",
        summary="Extend Click's deprecation UX on Command and Parameter with a `replacement` parameter that appends migration guidance to warnings, help pages, and info dicts.",
        upstream_probe_symbols=["self.replacement"],
        target_files=["src/click/core.py"],
        regression_test_files=["tests/test_options.py", "tests/test_commands.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept `replacement: str | None = None` on `click.Command.__init__` and `click.Parameter.__init__` (inherited by `Option` and `Argument`) and store it on `self.replacement`.",
            "When `deprecated` is truthy and `replacement` is provided, format help labels as `(DEPRECATED: Use '<replacement>' instead.)` when `deprecated=True`, or `(DEPRECATED: <reason> Use '<replacement>' instead.)` when `deprecated` is a custom string.",
            "When a deprecated command or parameter with `replacement` is invoked, append `Use '<replacement>' instead.` to the `DeprecationWarning` stderr message.",
            "Preserve existing `(DEPRECATED)` formatting unchanged when `replacement` is None.",
            "Expose `\"replacement\": self.replacement` in `Command.to_info_dict(ctx)` and `Parameter.to_info_dict()` only when `self.replacement is not None`.",
        ],
        public_api_notes=[
            "click.core.Command.__init__(..., deprecated: bool | str = False, replacement: str | None = None)",
            "click.core.Parameter.__init__(..., deprecated: bool | str = False, help: str | None = None, replacement: str | None = None)",
            "click.core.Command.to_info_dict(self, ctx: Context) -> dict[str, t.Any]",
            "click.core.Parameter.to_info_dict(self) -> dict[str, t.Any]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_options.py", "tests/test_commands.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 7: Machine-Readable --help-json Option (formatting_and_output_layout — hard)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_help_format_json(base_commit: git.Commit) -> SynthesizedFeature:
    core_before = _read_blob(base_commit, "src/click/core.py")
    dec_before = _read_blob(base_commit, "src/click/decorators.py")

    core_after = core_before
    core_after = _replace_once(
        core_after,
        """        help_option_names: list[str] | None = None,
        token_normalize_func: t.Callable[[str], str] | None = None,""",
        """        help_option_names: list[str] | None = None,
        help_json_option_names: cabc.Sequence[str] | None = None,
        token_normalize_func: t.Callable[[str], str] | None = None,""",
        "help_json Context.__init__ sig",
    )
    core_after = _replace_once(
        core_after,
        """        #: The names for the help options.
        self.help_option_names = help_option_names""",
        """        #: The names for the help options.
        self.help_option_names = help_option_names

        if help_json_option_names is None:
            if parent is not None:
                help_json_option_names = parent.help_json_option_names
            else:
                help_json_option_names = ()

        self.help_json_option_names: tuple[str, ...] = tuple(help_json_option_names)""",
        "help_json Context.__init__ assign",
    )
    core_after = _replace_once(
        core_after,
        """        self.add_help_option = add_help_option
        self._help_option = None""",
        """        self.add_help_option = add_help_option
        self._help_option = None
        self._help_json_option: Option | None = None""",
        "help_json Command.__init__ cache",
    )
    core_after = _replace_once(
        core_after,
        """        help_option = self.get_help_option(ctx)

        if help_option is not None:
            params = [*params, help_option]""",
        """        help_option = self.get_help_option(ctx)

        if help_option is not None:
            params = [*params, help_option]

        help_json_option = self.get_help_json_option(ctx)

        if help_json_option is not None:
            params = [*params, help_json_option]""",
        "help_json Command.get_params",
    )
    core_after = _replace_once(
        core_after,
        """        return self._help_option

    def make_parser(self, ctx: Context) -> _OptionParser:""",
        """        return self._help_option

    def get_help_json_option_names(self, ctx: Context) -> list[str]:
        \"\"\"Returns the names for the JSON help option, omitting colliding names.\"\"\"
        all_names = dict.fromkeys(ctx.help_json_option_names)
        for param in self.params:
            for name in (*param.opts, *param.secondary_opts):
                all_names.pop(name, None)
        return list(all_names)

    def get_help_json_option(self, ctx: Context) -> Option | None:
        \"\"\"Returns the eager ``--help-json`` option object when configured on Context.\"\"\"
        names = self.get_help_json_option_names(ctx)
        if not names or not self.add_help_option:
            return None

        if self._help_json_option is None:
            from .decorators import help_json_option

            help_json_option(*names, "_click_default_help_json")(self)
            self._help_json_option = self.params.pop()  # type: ignore[assignment]

        return self._help_json_option

    def make_parser(self, ctx: Context) -> _OptionParser:""",
        "help_json Command methods",
    )

    dec_after = _replace_once(
        dec_before,
        """    kwargs.setdefault("callback", show_help)

    return option(*param_decls, **kwargs)""",
        """    kwargs.setdefault("callback", show_help)

    return option(*param_decls, **kwargs)


def help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]:
    \"\"\"Pre-configured eager option that prints ``ctx.to_info_dict()`` as JSON and exits.\"\"\"
    import json

    def show_help_json(ctx: Context, param: Parameter, value: bool) -> None:
        if value and not ctx.resilient_parsing:
            echo(json.dumps(ctx.to_info_dict(), indent=2, default=str), color=ctx.color)
            ctx.exit()

    if not param_decls:
        param_decls = ("--help-json",)

    kwargs.setdefault("is_flag", True)
    kwargs.setdefault("expose_value", False)
    kwargs.setdefault("is_eager", True)
    kwargs.setdefault("help", _("Show the help as JSON and exit."))
    kwargs.setdefault("callback", show_help_json)
    return option(*param_decls, **kwargs)""",
        "help_json_option decorator",
    )

    test_code = '''"""Feature verification tests for machine-readable --help-json introspection."""

from __future__ import annotations

import json
import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_help_json_outputs_valid_command_schema(runner):
    @click.command(context_settings={"help_json_option_names": ["--help-json"]})
    @click.option("--count", default=3, type=int, help="Repeat count.")
    @click.argument("target")
    def greet(count, target):
        """Greet a target."""
        click.echo(target)

    res = runner.invoke(greet, ["--help-json"])
    assert res.exit_code == 0
    payload = json.loads(res.output)
    assert payload["command"]["name"] == "greet"
    param_names = [p["name"] for p in payload["command"]["params"]]
    assert "count" in param_names
    assert "target" in param_names


def test_help_json_works_on_groups_and_inherits_to_subcommands(runner):
    @click.group(context_settings={"help_json_option_names": ["--help-json"]})
    def cli():
        """Root CLI."""

    @cli.command()
    @click.option("--force", is_flag=True)
    def deploy(force):
        """Deploy release."""

    res_root = runner.invoke(cli, ["--help-json"])
    assert res_root.exit_code == 0
    root_data = json.loads(res_root.output)
    assert "deploy" in root_data["command"]["commands"]

    res_sub = runner.invoke(cli, ["deploy", "--help-json"])
    assert res_sub.exit_code == 0
    sub_data = json.loads(res_sub.output)
    assert sub_data["command"]["name"] == "deploy"


def test_help_json_listed_in_standard_help_output(runner):
    @click.command(context_settings={"help_json_option_names": ["--help-json"]})
    def cli():
        pass

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert "--help-json" in res.output
    assert "Show the help as JSON and exit." in res.output


def test_help_json_disabled_by_default_and_respects_user_flag_override(runner):
    @click.command()
    def plain():
        click.echo("plain")

    res_plain = runner.invoke(plain, ["--help"])
    assert "--help-json" not in res_plain.output

    @click.command(context_settings={"help_json_option_names": ["--help-json"]})
    @click.option("--help-json", "custom", is_flag=True)
    def overridden(custom):
        click.echo(f"custom={custom}")

    res_ov = runner.invoke(overridden, ["--help-json"])
    assert res_ov.exit_code == 0
    assert res_ov.output == "custom=True\\n"
'''

    before_map = {"src/click/core.py": core_before, "src/click/decorators.py": dec_before}
    after_map = {"src/click/core.py": core_after, "src/click/decorators.py": dec_after}
    return SynthesizedFeature(
        task_slug="click-help-format-json",
        title="Add machine-readable `--help-json` option via `Context(help_json_option_names=...)`",
        archetype="formatting_and_output_layout",
        summary="Enable Click commands and groups to emit deterministic JSON CLI schemas via configurable eager JSON help flags inherited through Context.",
        upstream_probe_symbols=["help_json_option_names", "help_json_option"],
        target_files=["src/click/core.py", "src/click/decorators.py"],
        regression_test_files=["tests/test_commands.py", "tests/test_formatting.py", "tests/test_info_dict.py"],
        behavioral_requirements=[
            "Accept `help_json_option_names: cabc.Sequence[str] | None = None` in `click.Context.__init__` (defaulting to parent's value if present, else `()`), configurable via `context_settings={'help_json_option_names': ['--help-json']}`.",
            "Add `Command.get_help_json_option_names(ctx)` and `Command.get_help_json_option(ctx)` (and attach the option in `Command.get_params(ctx)`), dropping any flag names already claimed by user-defined parameters and respecting `add_help_option=False`.",
            "Add `click.decorators.help_json_option(*param_decls, **kwargs)` producing an eager, non-exposed flag option with help text `\"Show the help as JSON and exit.\"`.",
            "When invoked (and `ctx.resilient_parsing` is False), serialize `ctx.to_info_dict()` via `json.dumps(..., indent=2, default=str)`, print it with `echo(..., color=ctx.color)`, and exit with code 0.",
            "Leave standard commands untouched when `help_json_option_names` is empty (default).",
        ],
        public_api_notes=[
            "click.core.Context.__init__(..., help_json_option_names: cabc.Sequence[str] | None = None, ...)",
            "click.core.Command.get_help_json_option_names(self, ctx: Context) -> list[str]",
            "click.core.Command.get_help_json_option(self, ctx: Context) -> Option | None",
            "click.decorators.help_json_option(*param_decls: str, **kwargs: t.Any) -> t.Callable[[FC], FC]",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_commands.py", "tests/test_formatting.py", "tests/test_info_dict.py"], max_per_file=5
        ),
    )


# ─────────────────────────────────────────────────────────────────────────────
# Feature 8: CliRunner Result.json() & output_lines (formatting_and_output_layout — easy)
# ─────────────────────────────────────────────────────────────────────────────
def _synth_clirunner_json_result(base_commit: git.Commit) -> SynthesizedFeature:
    testing_before = _read_blob(base_commit, "src/click/testing.py")
    testing_after = _replace_once(
        testing_before,
        """    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>" """,
        """    @property
    def output_lines(self) -> list[str]:
        \"\"\"Return ``self.output`` split into individual lines without line endings.\"\"\"
        return self.output.splitlines()

    def json(self, **kwargs: t.Any) -> t.Any:
        \"\"\"Parse ``self.stdout`` (or ``self.output`` if stdout is empty) as JSON.

        Raises :exc:`ValueError` with exit code and output context if decoding fails.
        \"\"\"
        import json as _json

        raw = self.stdout if self.stdout.strip() else self.output
        if not raw.strip():
            raise ValueError(
                f"Cannot parse JSON from empty CLI output (exit_code={self.exit_code})."
            )
        try:
            return _json.loads(raw, **kwargs)
        except _json.JSONDecodeError as exc:
            preview = raw.strip()[:120]
            raise ValueError(
                f"Invalid JSON in CLI output (exit_code={self.exit_code}): {exc.msg} — {preview!r}"
            ) from exc

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>" """,
        "Result.json trailing space check",
    ) if 'return f"<{type(self).__name__} {exc_str}>" ' in testing_before else _replace_once(
        testing_before,
        """    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"\n""",
        """    @property
    def output_lines(self) -> list[str]:
        \"\"\"Return ``self.output`` split into individual lines without line endings.\"\"\"
        return self.output.splitlines()

    def json(self, **kwargs: t.Any) -> t.Any:
        \"\"\"Parse ``self.stdout`` (or ``self.output`` if stdout is empty) as JSON.

        Raises :exc:`ValueError` with exit code and output context if decoding fails.
        \"\"\"
        import json as _json

        raw = self.stdout if self.stdout.strip() else self.output
        if not raw.strip():
            raise ValueError(
                f"Cannot parse JSON from empty CLI output (exit_code={self.exit_code})."
            )
        try:
            return _json.loads(raw, **kwargs)
        except _json.JSONDecodeError as exc:
            preview = raw.strip()[:120]
            raise ValueError(
                f"Invalid JSON in CLI output (exit_code={self.exit_code}): {exc.msg} — {preview!r}"
            ) from exc

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"\n""",
        "Result.json and output_lines",
    )

    test_code = '''"""Feature verification tests for CliRunner Result.json() and Result.output_lines."""

from __future__ import annotations

import json
import pytest
import click
from click.testing import CliRunner


@pytest.fixture(scope="function")
def runner():
    return CliRunner()


def test_result_json_parses_stdout_ignoring_stderr_noise(runner):
    @click.command()
    def emit():
        click.echo("warning: noisy log", err=True)
        click.echo(json.dumps({"status": "ok", "count": 42}))

    res = runner.invoke(emit)
    assert res.exit_code == 0
    assert res.json() == {"status": "ok", "count": 42}


def test_result_json_forwards_json_loads_kwargs(runner):
    @click.command()
    def emit():
        click.echo('{"price": 19.5}')

    res = runner.invoke(emit)
    parsed = res.json(parse_float=str)
    assert parsed == {"price": "19.5"}


def test_result_json_raises_descriptive_value_error_on_empty_or_invalid(runner):
    @click.command()
    def silent():
        pass

    @click.command()
    def broken():
        click.echo("not-json-output")

    res_empty = runner.invoke(silent)
    with pytest.raises(ValueError, match="empty CLI output"):
        res_empty.json()

    res_bad = runner.invoke(broken)
    with pytest.raises(ValueError, match="Invalid JSON in CLI output"):
        res_bad.json()


def test_result_output_lines_splits_cleanly(runner):
    @click.command()
    def lines():
        click.echo("alpha")
        click.echo("beta")
        click.echo("gamma")

    res = runner.invoke(lines)
    assert res.output_lines == ["alpha", "beta", "gamma"]
'''

    before_map = {"src/click/testing.py": testing_before}
    after_map = {"src/click/testing.py": testing_after}
    return SynthesizedFeature(
        task_slug="click-clirunner-json-result",
        title="Add `Result.json()` and `Result.output_lines` helpers to `click.testing.Result`",
        archetype="formatting_and_output_layout",
        summary="Extend Click's CliRunner Result object with structured JSON parsing (with clear error diagnostics) and line-split output inspection.",
        upstream_probe_symbols=["def output_lines", "def json("],
        target_files=["src/click/testing.py"],
        regression_test_files=["tests/test_testing.py", "tests/test_basic.py"],
        behavioral_requirements=[
            "Add an `output_lines` property on `click.testing.Result` returning `self.output.splitlines()`.",
            "Add `Result.json(self, **kwargs: t.Any) -> t.Any` that parses `self.stdout` (falling back to `self.output` if `self.stdout` is blank) using `json.loads(raw, **kwargs)`.",
            "Ignore stderr noise when valid JSON is written to stdout.",
            "Raise `ValueError` containing `\"empty CLI output\"` and `exit_code` when output is blank, and `ValueError` containing `\"Invalid JSON in CLI output\"` and `exit_code` when decoding fails.",
        ],
        public_api_notes=[
            "click.testing.Result.output_lines -> list[str]",
            "click.testing.Result.json(self, **kwargs: t.Any) -> t.Any",
        ],
        patched_sources=after_map,
        unified_diff=_make_unified_diff(before_map, after_map),
        test_outputs_code=test_code,
        fail_to_pass_tests=_extract_test_node_ids(test_code),
        pass_to_pass_tests=_discover_pass_to_pass_tests(
            base_commit, ["tests/test_testing.py", "tests/test_basic.py"], max_per_file=5
        ),
    )


FEATURE_GENERATORS: list[Callable[[git.Commit], SynthesizedFeature]] = [
    _synth_exclusive_groups,
    _synth_requires_options,
    _synth_group_aliases,
    _synth_group_default_command,
    _synth_regex_param_type,
    _synth_deprecated_replacement,
    _synth_help_format_json,
    _synth_clirunner_json_result,
]


def synthesize_novel_features(
    repo: git.Repo,
    base_commit_sha: str,
    num_tasks: int = 8,
) -> list[SynthesizedFeature]:
    """Synthesize archetype-balanced, verified non-upstream feature tasks at `base_commit_sha`."""
    base_commit = repo.commit(base_commit_sha)
    head_commit = repo.head.commit

    all_features: list[SynthesizedFeature] = []
    for builder in FEATURE_GENERATORS:
        feat = builder(base_commit)
        # Automated Upstream Non-Existence Proof against BOTH base_commit AND upstream HEAD
        absent = True
        for fpath in feat.target_files:
            base_txt = _read_blob(base_commit, fpath)
            head_txt = _read_blob(head_commit, fpath)
            for probe in feat.upstream_probe_symbols:
                if probe in base_txt or probe in head_txt:
                    absent = False
        feat.upstream_absent_verified = absent
        # AST syntax validation on every patched source & test file
        for fpath, content in feat.patched_sources.items():
            ast.parse(content, filename=fpath)
        ast.parse(feat.test_outputs_code, filename="test_outputs.py")
        all_features.append(feat)

    # Round-robin balance across all 4 archetypes for any requested num_tasks (e.g. 5 or 8)
    by_arch: dict[str, list[SynthesizedFeature]] = {a: [] for a in ARCHETYPES}
    for f in all_features:
        by_arch[f.archetype].append(f)

    selected: list[SynthesizedFeature] = []
    while len(selected) < min(num_tasks, len(all_features)):
        progressed = False
        for arch in ARCHETYPES:
            if len(selected) >= num_tasks:
                break
            if by_arch[arch]:
                selected.append(by_arch[arch].pop(0))
                progressed = True
        if not progressed:
            break
    return selected
