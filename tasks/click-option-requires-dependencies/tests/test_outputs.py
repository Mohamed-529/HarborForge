"""Feature verification tests for Option(requires_options=...) dependency rules."""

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
    assert res_cli.output == "cert.pem:key.pem\n"

    res_env = runner.invoke(serve, ["--tls-cert", "cert.pem"], env={"APP_TLS_KEY": "env.pem"})
    assert res_env.exit_code == 0
    assert res_env.output == "cert.pem:env.pem\n"


def test_requires_options_inactive_when_parent_option_not_passed(runner):
    @click.command()
    @click.option("--tls-cert", requires_options=["tls_key"])
    @click.option("--tls-key")
    def serve(tls_cert, tls_key):
        click.echo("plain")

    res = runner.invoke(serve, [])
    assert res.exit_code == 0
    assert res.output == "plain\n"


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
    assert res_ok.output == "alice:secret\n"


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
