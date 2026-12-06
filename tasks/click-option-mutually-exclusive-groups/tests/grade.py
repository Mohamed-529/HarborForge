#!/usr/bin/env python3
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
    (LOGS_DIR / "reward.txt").write_text(reward_str + "\n", encoding="utf-8")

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
