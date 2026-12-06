"""Feature verification tests for click.RegexParamType."""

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
    @click.option("--tag", type=click.RegexParamType(r"v\d+\.\d+\.\d+"))
    def release(tag):
        click.echo(f"tag={tag}")

    ok = runner.invoke(release, ["--tag", "v1.2.3"])
    assert ok.exit_code == 0
    assert ok.output == "tag=v1.2.3\n"

    bad = runner.invoke(release, ["--tag", "v1.2.3-extra"])
    assert bad.exit_code == 2
    assert "does not match pattern" in bad.output


def test_regex_param_type_search_mode_and_flags(runner):
    @click.command()
    @click.option(
        "--code",
        type=click.RegexParamType(r"abc-\d+", flags=re.IGNORECASE, fullmatch=False),
    )
    def check(code):
        click.echo(code)

    res = runner.invoke(check, ["--code", "prefix-ABC-42-suffix"])
    assert res.exit_code == 0
    assert res.output == "prefix-ABC-42-suffix\n"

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
    rtype = click.RegexParamType(r"\d{4}", fullmatch=True)

    @click.command()
    @click.option("--year", type=rtype)
    def cli(year):
        pass

    res = runner.invoke(cli, ["--help"])
    assert res.exit_code == 0
    assert r"REGEX(\d{4})" in res.output

    info = rtype.to_info_dict()
    assert info["name"] == "regex"
    assert info["pattern"] == r"\d{4}"
    assert info["fullmatch"] is True
