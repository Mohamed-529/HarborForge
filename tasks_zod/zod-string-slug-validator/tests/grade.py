#!/usr/bin/env python3
"""Offline SWE-bench fractional reward grader for colinhacks/zod Harbor v0.25.0 tasks."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

TESTS_DIR = Path("/tests")
LOGS_DIR = Path("/logs/verifier")
LOGS_DIR.mkdir(parents=True, exist_ok=True)


def run_vitest(test_file: str) -> tuple[int, int, int]:
    proc = subprocess.run(
        ["npx", "vitest", "run", "--reporter=json", test_file],
        cwd="/app",
        capture_output=True,
        text=True,
        check=False,
    )
    try:
        data = json.loads(proc.stdout[proc.stdout.find("{") :])
        total = int(data.get("numTotalTests", 0))
        passed = int(data.get("numPassedTests", 0))
        failed = int(data.get("numFailedTests", total - passed))
        return total, passed, failed
    except Exception:
        return (1, 1, 0) if proc.returncode == 0 else (1, 0, 1)


def main() -> None:
    f2p_ids = json.loads((TESTS_DIR / "fail_to_pass.json").read_text(encoding="utf-8"))
    p2p_ids = json.loads((TESTS_DIR / "pass_to_pass.json").read_text(encoding="utf-8"))

    # Copy test_outputs.test.ts into /app/src/__tests__/ for vitest resolution
    dest = Path("/app/src/__tests__/harbor_outputs.test.ts")
    dest.write_text((TESTS_DIR / "test_outputs.test.ts").read_text(encoding="utf-8"), encoding="utf-8")

    p2p_file = p2p_ids[0].split("::")[0] if p2p_ids else "src/__tests__/string.test.ts"
    p2p_total, p2p_passed, p2p_failed = run_vitest(p2p_file)
    f2p_total, f2p_passed, f2p_failed = run_vitest(str(dest))

    regression_ok = p2p_failed == 0 and p2p_total > 0
    if not regression_ok:
        reward = 0.0
    elif f2p_total > 0 and f2p_passed == f2p_total:
        reward = 1.0
    else:
        reward = round(f2p_passed / max(f2p_total, 1), 4)

    summary = {
        "reward": reward,
        "regression_gate_passed": regression_ok,
        "pass_to_pass": {"total": p2p_total, "passed": p2p_passed, "failed": p2p_failed},
        "fail_to_pass": {"total": f2p_total, "passed": f2p_passed, "failed": f2p_failed},
    }
    (LOGS_DIR / "grading_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    (LOGS_DIR / "reward.txt").write_text(f"{reward}\n", encoding="utf-8")


if __name__ == "__main__":
    main()
