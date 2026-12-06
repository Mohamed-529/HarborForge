"""Feature verification tests for machine-readable --help-json introspection."""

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
    assert res_ov.output == "custom=True\n"
