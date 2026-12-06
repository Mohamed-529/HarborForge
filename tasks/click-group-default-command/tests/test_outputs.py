"""Feature verification tests for Group(default_command=...) dispatch."""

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
    assert res_empty.output == "running:all\n"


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
    assert res_arg.output == "running:api-server\n"

    res_explicit = runner.invoke(cli, ["status"])
    assert res_explicit.exit_code == 0
    assert res_explicit.output == "status:ok\n"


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
