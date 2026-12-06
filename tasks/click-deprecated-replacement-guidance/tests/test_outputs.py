"""Feature verification tests for structured deprecation replacement guidance."""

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
