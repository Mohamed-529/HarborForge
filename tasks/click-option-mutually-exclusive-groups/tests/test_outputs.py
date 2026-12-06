"""Feature verification tests for mutually exclusive option groups."""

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
    assert res_none.output == "json=False,yaml=False\n"

    res_one = runner.invoke(export, ["--json"])
    assert res_one.exit_code == 0
    assert res_one.output == "json=True,yaml=False\n"


def test_exclusive_group_ignores_default_values(runner):
    @click.command()
    @click.option("--host", default="localhost", exclusive_group="target")
    @click.option("--socket", default=None, exclusive_group="target")
    def connect(host, socket):
        click.echo(f"host={host},socket={socket}")

    # Default on --host must not conflict with explicitly passed --socket
    res = runner.invoke(connect, ["--socket", "/tmp/app.sock"])
    assert res.exit_code == 0
    assert res.output == "host=localhost,socket=/tmp/app.sock\n"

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
    assert res.output == "json=True,quiet=True\n"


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
