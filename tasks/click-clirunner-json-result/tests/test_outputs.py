"""Feature verification tests for CliRunner Result.json() and Result.output_lines."""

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
