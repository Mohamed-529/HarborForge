"""Feature verification tests for Group subcommand aliases."""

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
        assert res.output == "deploying:prod\n"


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
    assert res.output == "primary-run\n"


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
