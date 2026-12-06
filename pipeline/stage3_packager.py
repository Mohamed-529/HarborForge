"""Stage 3: Strict Harbor v0.25.0 Feature Task Packager.

Auto-packages each audited novel feature candidate into a standardized Harbor
v0.25.0 task bundle passing `harbor lint --select ALL` and all Innodata AI
Hackathon Track 1 requirements:
  - instruction.md            (zero-leakage behavioral specification)
  - task.toml                 (schema_version = "1.4", pinned 40-char `base_commit`,
                               separate verifier, non-root agent)
  - environment/Dockerfile    (pinned SHA-256 Python 3.12, single 8.5.1 base commit,
                               zero git-history leakage)
  - solution/solve.sh         (executable oracle reference patch)
  - tests/Dockerfile          (isolated separate verifier image with pinned pytest + CTRF)
  - tests/fail_to_pass.json   (SWE-bench feature test node IDs)
  - tests/pass_to_pass.json   (real existing Click 8.5.1 regression test node IDs)
  - tests/test_outputs.py     (self-contained novel feature verification suite)
  - tests/grade.py            (exact official fractional reward grading harness)
  - tests/test.sh             (offline Harbor verifier entrypoint)
"""

from __future__ import annotations

import ast
import json
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import git
import tomli_w
from harbor.models.task.config import TaskConfig

from pipeline.config import (
    DEFAULT_AUTHOR_EMAIL,
    DEFAULT_AUTHOR_NAME,
    FLIT_CORE_VERSION,
    HARBOR_AGENT_USER,
    HARBOR_PACKAGE_ORG,
    HARBOR_SCHEMA_VERSION,
    HARBOR_WORKDIR,
    PINNED_PYTHON_IMAGE,
    PYTEST_CTRF_VERSION,
    PYTEST_VERSION,
    REPO_LICENSE,
    PipelineConfig,
)
from pipeline.stage1_miner import MinedCandidate
from pipeline.stage2_spec_generator import LeakageAuditResult, generate_instruction


@dataclass
class PackagedTask:
    """Metadata returned after packaging a Harbor v0.25.0 task bundle."""

    task_slug: str
    task_dir: Path
    candidate: MinedCandidate
    leakage_audit: LeakageAuditResult
    extracted_test_count: int
    pass_to_pass_count: int
    task_toml_valid: bool


def _build_environment_dockerfile(candidate: MinedCandidate, repo_url: str) -> str:
    """Build pinned, zero-git-leakage agent container Dockerfile rooted at 8.5.1."""
    return f"""FROM {PINNED_PYTHON_IMAGE}

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git ca-certificates patch \\
    && rm -rf /var/lib/apt/lists/*

# Shared cached tooling layer across all generated Click tasks
RUN pip install --no-cache-dir flit-core=={FLIT_CORE_VERSION} pytest=={PYTEST_VERSION}

WORKDIR {HARBOR_WORKDIR}

# Zero-leakage pinned release baseline ({candidate.base_tag}): fetch ONLY the verified
# starting commit, purge git history & remotes, then initialize a clean 1-commit workspace.
RUN git init {HARBOR_WORKDIR} \\
    && git -C {HARBOR_WORKDIR} remote add origin {repo_url} \\
    && git -C {HARBOR_WORKDIR} fetch --depth 1 origin {candidate.base_commit_sha} \\
    && git -C {HARBOR_WORKDIR} checkout --detach FETCH_HEAD \\
    && rm -rf {HARBOR_WORKDIR}/.git \\
    && git -C {HARBOR_WORKDIR} init -b main \\
    && git -C {HARBOR_WORKDIR} config user.email "agent@harbor.local" \\
    && git -C {HARBOR_WORKDIR} config user.name "Harbor Agent" \\
    && git -C {HARBOR_WORKDIR} add -A \\
    && git -C {HARBOR_WORKDIR} commit -q -m "Baseline workspace snapshot ({candidate.base_tag})" \\
    && git config --system --add safe.directory '*' \\
    && pip install --no-cache-dir --no-build-isolation --no-deps -e {HARBOR_WORKDIR}

# Non-root agent user (satisfies Harbor v0.25.0 `root-agent` security lint rule)
RUN useradd -m -s /bin/bash {HARBOR_AGENT_USER} \\
    && chown -R {HARBOR_AGENT_USER}:{HARBOR_AGENT_USER} {HARBOR_WORKDIR}
"""


def _build_verifier_dockerfile(candidate: MinedCandidate, repo_url: str) -> str:
    """Build isolated Harbor v0.25.0 separate verifier Dockerfile rooted at 8.5.1."""
    return f"""FROM {PINNED_PYTHON_IMAGE}

RUN apt-get update \\
    && apt-get install -y --no-install-recommends git ca-certificates \\
    && rm -rf /var/lib/apt/lists/*

# Shared cached verifier tooling layer across all generated Click tasks
RUN pip install --no-cache-dir \\
        flit-core=={FLIT_CORE_VERSION} \\
        pytest=={PYTEST_VERSION} \\
        pytest-json-ctrf=={PYTEST_CTRF_VERSION}

WORKDIR {HARBOR_WORKDIR}

# Prepare clean pinned baseline ({candidate.base_tag}); Harbor copies the agent's collected
# /app/src/click artifact over this directory prior to executing /tests/test.sh.
RUN git init {HARBOR_WORKDIR} \\
    && git -C {HARBOR_WORKDIR} remote add origin {repo_url} \\
    && git -C {HARBOR_WORKDIR} fetch --depth 1 origin {candidate.base_commit_sha} \\
    && git -C {HARBOR_WORKDIR} checkout --detach FETCH_HEAD \\
    && rm -rf {HARBOR_WORKDIR}/.git \\
    && mkdir -p {HARBOR_WORKDIR}/src/click /logs/verifier \\
    && pip install --no-cache-dir --no-build-isolation --no-deps -e {HARBOR_WORKDIR}

COPY . /tests/
RUN chmod +x /tests/test.sh /tests/grade.py
"""


def _build_grade_py() -> str:
    """Build exact SWE-bench + Innodata Track 1 fractional reward grader.

    Reward rule (per official Track 1 specification):
      - Run all `pass_to_pass` existing Click regression tests. If ANY fails -> 0.0.
      - Run all `fail_to_pass` novel feature tests.
      - If ALL `fail_to_pass` pass -> 1.0; otherwise -> passed_f2p / total_f2p.
    """
    return '''#!/usr/bin/env python3
"""Deterministic Harbor v0.25.0 SWE-bench Fractional Reward Grader."""

from __future__ import annotations

import json
import pathlib
import subprocess

LOGS_DIR = pathlib.Path("/logs/verifier")
TESTS_DIR = pathlib.Path("/tests")
APP_DIR = pathlib.Path("/app")


def _parse_ctrf(path: pathlib.Path) -> tuple[int, int, int]:
    if not path.exists():
        return 0, 0, 0
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        summary = (data.get("results") or {}).get("summary") or {}
        total = int(summary.get("tests") or 0)
        passed = int(summary.get("passed") or 0)
        failed = int(summary.get("failed") or 0) + int(summary.get("other") or 0)
        return total, passed, failed
    except Exception:
        return 0, 0, 0


def _run_suite(node_ids: list[str], ctrf_out: pathlib.Path) -> tuple[int, int, int, int]:
    if not node_ids:
        return 0, 0, 0, 0
    cmd = [
        "pytest",
        "-c",
        "/app/pyproject.toml",
        "--ctrf",
        str(ctrf_out),
        "-rA",
        *node_ids,
    ]
    proc = subprocess.run(cmd, cwd=str(APP_DIR), check=False)
    total, passed, failed = _parse_ctrf(ctrf_out)
    return proc.returncode, total, passed, failed


def main() -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    p2p_nodes = json.loads((TESTS_DIR / "pass_to_pass.json").read_text(encoding="utf-8"))
    f2p_nodes = json.loads((TESTS_DIR / "fail_to_pass.json").read_text(encoding="utf-8"))

    print("=== [1/2] Running pass_to_pass regression suite ===")
    p2p_rc, p2p_total, p2p_passed, p2p_failed = _run_suite(
        p2p_nodes, LOGS_DIR / "ctrf_p2p.json"
    )

    print("=== [2/2] Running fail_to_pass feature suite ===")
    f2p_rc, f2p_total, f2p_passed, f2p_failed = _run_suite(
        f2p_nodes, LOGS_DIR / "ctrf.json"
    )

    regression_ok = (p2p_rc == 0) and (p2p_failed == 0) and (p2p_total > 0) and (p2p_passed == p2p_total)

    if not regression_ok:
        reward = 0.0
    elif f2p_rc == 0 and f2p_failed == 0 and f2p_total > 0 and f2p_passed == f2p_total:
        reward = 1.0
    elif f2p_total > 0:
        reward = round(f2p_passed / f2p_total, 4)
    else:
        reward = 0.0

    reward_str = "1.0" if reward == 1.0 else ("0.0" if reward == 0.0 else f"{reward:.4f}")
    (LOGS_DIR / "reward.txt").write_text(reward_str + "\\n", encoding="utf-8")

    summary = {
        "reward": reward,
        "regression_gate_passed": regression_ok,
        "pass_to_pass": {
            "exit_code": p2p_rc,
            "total": p2p_total,
            "passed": p2p_passed,
            "failed": p2p_failed,
        },
        "fail_to_pass": {
            "exit_code": f2p_rc,
            "total": f2p_total,
            "passed": f2p_passed,
            "failed": f2p_failed,
        },
    }
    (LOGS_DIR / "grading_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(
        f"=== Grading Summary: reward={reward_str} | "
        f"pass_to_pass={p2p_passed}/{p2p_total} | fail_to_pass={f2p_passed}/{f2p_total} ==="
    )


if __name__ == "__main__":
    main()
'''


def _build_test_sh() -> str:
    """Build deterministic offline Harbor v0.25.0 verifier entrypoint script."""
    return """#!/bin/bash
set -uo pipefail

mkdir -p /logs/verifier

python3 /tests/grade.py || echo 0.0 > /logs/verifier/reward.txt
if [ ! -f /logs/verifier/reward.txt ]; then
  echo 0.0 > /logs/verifier/reward.txt
fi
"""


def _build_solve_sh(candidate: MinedCandidate) -> str:
    """Build executable oracle reference patch script applying ONLY src/click changes."""
    patch = candidate.unified_diff
    if not patch.endswith("\n"):
        patch += "\n"
    return f"""#!/bin/bash
set -euo pipefail

cd {HARBOR_WORKDIR}

git apply --whitespace=nowarn <<'HARBOR_ORACLE_PATCH_EOF'
{patch}HARBOR_ORACLE_PATCH_EOF
"""


def _build_task_toml(
    candidate: MinedCandidate,
    config: PipelineConfig,
    spec_completeness_score: float = 100.0,
) -> str:
    """Construct and validate a Harbor v0.25.0 `task.toml` via Harbor's Pydantic TaskConfig."""
    clean_desc = candidate.commit_summary.strip()
    doc: dict[str, Any] = {
        "schema_version": HARBOR_SCHEMA_VERSION,
        "artifacts": [
            {
                "source": f"{HARBOR_WORKDIR}/src/click",
                "exclude": ["**/__pycache__", "**/*.pyc"],
            }
        ],
        "task": {
            "name": f"{HARBOR_PACKAGE_ORG}/{candidate.task_slug}",
            "version": "1.0.0",
            "description": clean_desc,
            "authors": [
                {
                    "name": DEFAULT_AUTHOR_NAME,
                    "email": DEFAULT_AUTHOR_EMAIL,
                }
            ],
            "keywords": candidate.tags,
        },
        "metadata": {
            "base_commit": candidate.base_commit_sha,
            "base_tag": candidate.base_tag,
            "repository": "https://github.com/pallets/click",
            "license": REPO_LICENSE,
            "archetype": candidate.archetype,
            "difficulty": candidate.difficulty,
            "category": candidate.category,
            "tags": candidate.tags,
            "upstream_absent_verified": candidate.upstream_absent_verified,
            "fail_to_pass_count": len(candidate.fail_to_pass_tests),
            "pass_to_pass_count": len(candidate.pass_to_pass_tests),
            "ast_complexity_score": candidate.ast_complexity_score,
            "cyclomatic_complexity_delta": candidate.cyclomatic_complexity_delta,
            "cross_file_coupling_score": candidate.cross_file_coupling_score,
            "spec_completeness_score": spec_completeness_score,
            "multi_file": len(candidate.src_files) > 1,
            "zero_leakage_audited": True,
        },
        "verifier": {
            "timeout_sec": config.verifier_timeout_sec,
            "environment_mode": "separate",
        },
        "agent": {
            "timeout_sec": config.agent_timeout_sec,
            "user": HARBOR_AGENT_USER,
        },
        "environment": {
            "network_mode": "public",
            "build_timeout_sec": config.build_timeout_sec,
            "os": "linux",
            "cpus": 2,
            "memory_mb": 2048,
            "storage_mb": 4096,
            "workdir": HARBOR_WORKDIR,
        },
    }
    toml_str = tomli_w.dumps(doc)
    # Validate directly against Harbor v0.25.0's TaskConfig model!
    TaskConfig.model_validate_toml(toml_str)
    return toml_str


def _build_task_readme(candidate: MinedCandidate, f2p_count: int, p2p_count: int) -> str:
    clean_title = candidate.commit_summary.strip()
    return f"""# {HARBOR_PACKAGE_ORG}/{candidate.task_slug}

**Feature Task:** {clean_title}

- **Base Release / Commit:** `pallets/click@{candidate.base_tag}` (`{candidate.base_commit_sha}`)
- **Upstream Absence Proof:** Verified absent at both `{candidate.base_tag}` and `HEAD`
- **Archetype:** `{candidate.archetype}` · **Difficulty:** `{candidate.difficulty}` · **Category:** `{candidate.category}`
- **AST Complexity Score:** `{candidate.ast_complexity_score}` (`ΔCC = {candidate.cyclomatic_complexity_delta:+d}`, coupling `{candidate.cross_file_coupling_score}`)
- **Target Modules:** `{", ".join(candidate.src_files)}`
- **SWE-bench Verifier Suites:** `{f2p_count}` `fail_to_pass` feature tests + `{p2p_count}` `pass_to_pass` Click regression tests (fractional reward grading)
- **Zero-Leakage Audited:** Yes (`0` private symbols, line numbers, commit hashes, or test assertions in `instruction.md`)

## Verify with Harbor v0.25.0

```bash
harbor lint --select ALL .
harbor run -p . -a nop -k 1 -o /tmp/nop_out --no-delete -y      # Gate 1: reward = 0.0 (all pass_to_pass pass)
harbor run -p . -a oracle -k 1 -o /tmp/oracle_out --no-delete -y # Gate 2: reward = 1.0 (all tests pass)
```
"""


def _make_executable(path: Path) -> None:
    mode = os.stat(path).st_mode
    os.chmod(path, mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


def package_candidate(
    repo: git.Repo,
    candidate: MinedCandidate,
    config: PipelineConfig,
) -> PackagedTask:
    """Package a single novel feature candidate into a strict Harbor v0.25.0 task folder."""
    # 1. Syntax-validate synthesized verifier suite
    test_outputs_code = candidate.test_outputs_code
    ast.parse(test_outputs_code)
    f2p_count = len(candidate.fail_to_pass_tests)
    p2p_count = len(candidate.pass_to_pass_tests)
    if f2p_count == 0 or p2p_count == 0:
        raise RuntimeError(
            f"Incomplete SWE-bench test inventory for {candidate.task_slug}: f2p={f2p_count}, p2p={p2p_count}"
        )

    # 2. Generate & strictly audit zero-leakage instruction.md
    instruction_md, audit = generate_instruction(
        repo=repo,
        candidate=candidate,
        test_outputs_code=test_outputs_code,
        llm_model=config.llm_model,
    )
    if not audit.passed:
        raise ValueError(
            f"Anti-leakage gate FAILED for {candidate.task_slug}: {audit.findings}"
        )

    # 3. Validate task.toml via Harbor v0.25.0 schema
    task_toml = _build_task_toml(candidate, config, audit.spec_completeness_score)

    # 4. Write strict Harbor v0.25.0 folder hierarchy
    task_dir = config.tasks_dir / candidate.task_slug
    env_dir = task_dir / "environment"
    sol_dir = task_dir / "solution"
    tests_dir = task_dir / "tests"
    for d in (env_dir, sol_dir, tests_dir):
        d.mkdir(parents=True, exist_ok=True)

    (task_dir / "instruction.md").write_text(instruction_md, encoding="utf-8")
    (task_dir / "task.toml").write_text(task_toml, encoding="utf-8")
    (task_dir / "README.md").write_text(
        _build_task_readme(candidate, f2p_count, p2p_count), encoding="utf-8"
    )
    (task_dir / ".gitignore").write_text(
        ".git/\n__pycache__/\n*.pyc\n.pytest_cache/\n", encoding="utf-8"
    )

    (env_dir / "Dockerfile").write_text(
        _build_environment_dockerfile(candidate, config.repo_url), encoding="utf-8"
    )

    solve_path = sol_dir / "solve.sh"
    solve_path.write_text(_build_solve_sh(candidate), encoding="utf-8")
    _make_executable(solve_path)

    (tests_dir / "Dockerfile").write_text(
        _build_verifier_dockerfile(candidate, config.repo_url), encoding="utf-8"
    )
    (tests_dir / "test_outputs.py").write_text(test_outputs_code, encoding="utf-8")
    (tests_dir / "fail_to_pass.json").write_text(
        json.dumps(candidate.fail_to_pass_tests, indent=2) + "\n", encoding="utf-8"
    )
    (tests_dir / "pass_to_pass.json").write_text(
        json.dumps(candidate.pass_to_pass_tests, indent=2) + "\n", encoding="utf-8"
    )
    grade_py_path = tests_dir / "grade.py"
    grade_py_path.write_text(_build_grade_py(), encoding="utf-8")
    _make_executable(grade_py_path)

    test_sh_path = tests_dir / "test.sh"
    test_sh_path.write_text(_build_test_sh(), encoding="utf-8")
    _make_executable(test_sh_path)

    return PackagedTask(
        task_slug=candidate.task_slug,
        task_dir=task_dir,
        candidate=candidate,
        leakage_audit=audit,
        extracted_test_count=f2p_count,
        pass_to_pass_count=p2p_count,
        task_toml_valid=True,
    )
