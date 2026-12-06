#!/usr/bin/env python3
"""Live Multi-Model Gemini Coding Benchmark Runner (Host Isolated Worktree Mode).

Evaluates multiple Gemini models (default: `gemini-3.1-flash-lite` vs
`gemini-3.5-flash-lite`) on all 8 `pallets/click@8.5.1` Harbor tasks using each
task's exact `instruction.md`, `tests/test_outputs.py` (fail_to_pass), and
Click 8.5.1 `tests/pass_to_pass.json` regression suite with the exact SWE-bench
fractional reward formula.

Requires `GEMINI_API_KEY` in the environment (never hardcoded).
Updates `results/multi_model_benchmark.json` and `results/report.json`.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pipeline.baseline_agent import _call_gemini_chat, _extract_unified_diff
from pipeline.config import (
    BASE_COMMIT_SHA,
    DEFAULT_CACHE_DIR,
    DEFAULT_EVAL_MODELS,
    DEFAULT_REPO_URL,
    DEFAULT_RESULTS_DIR,
    DEFAULT_TASKS_DIR,
    PROJECT_ROOT,
)
from pipeline.stage1_miner import ensure_repo_cloned


def _run_pytest_node_ids(workdir: Path, test_targets: list[str]) -> tuple[int, int, int]:
    """Run pytest on target test files/node IDs inside workdir and return (total, passed, failed)."""
    if not test_targets:
        return 0, 0, 0
    env = os.environ.copy()
    env["PYTHONPATH"] = str(workdir / "src")
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--tb=no", *test_targets],
        cwd=str(workdir),
        env=env,
        capture_output=True,
        text=True,
        timeout=90,
        check=False,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    passed = int(m.group(1)) if (m := re.search(r"(\d+)\s+passed", out)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+)\s+failed", out)) else 0
    errors = int(m.group(1)) if (m := re.search(r"(\d+)\s+error", out)) else 0
    total = passed + failed + errors
    if total == 0 and proc.returncode != 0:
        return len(test_targets), 0, len(test_targets)
    return total, passed, failed + errors


def evaluate_task_with_model(
    task_dir: Path,
    model: str,
    api_key: str,
    base_repo_dir: Path,
) -> dict[str, Any]:
    """Evaluate a single Harbor task against one Gemini model in a fresh temp clone."""
    slug = task_dir.name
    instruction = (task_dir / "instruction.md").read_text(encoding="utf-8")
    f2p_list = json.loads((task_dir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
    p2p_list = json.loads((task_dir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))

    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix=f"hf_{slug}_") as td:
        workdir = Path(td) / "app"
        subprocess.run(
            ["git", "clone", "--quiet", str(base_repo_dir), str(workdir)],
            check=True,
            capture_output=True,
        )
        subprocess.run(
            ["git", "-C", str(workdir), "checkout", "--quiet", BASE_COMMIT_SHA],
            check=True,
            capture_output=True,
        )

        # Read target files mentioned in instruction.md
        mentioned = sorted(set(re.findall(r"/app/(src/click/[a-zA-Z0-9_]+\.py)", instruction)))
        if not mentioned:
            mentioned = ["src/click/core.py"]

        snippets: list[str] = []
        for rel in mentioned[:2]:
            fp = workdir / rel
            if fp.exists():
                snippets.append(f"### {rel}\n```python\n{fp.read_text(encoding='utf-8')[:48000]}\n```")

        messages = [
            {
                "role": "system",
                "content": (
                    "You are a senior Python engineer working on pallets/click@8.5.1. "
                    "Implement the requested feature strictly according to the specification, "
                    "preserving all backward compatibility (including default to_info_dict() keys). "
                    "Return ONLY a JSON object of the form:\n"
                    '{"edits": [{"file": "src/click/...", "search": "exact existing lines", "replace": "new lines"}]}\n'
                    "Each `search` string MUST match the source file verbatim. No extra prose."
                ),
            },
            {
                "role": "user",
                "content": instruction + "\n\n## Source Files\n\n" + "\n\n".join(snippets),
            },
        ]

        usage = {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0}
        patch_applied = False
        error: str | None = None
        failure_category = "Solved"

        try:
            raw, usage = _call_gemini_chat(model, messages, api_key, timeout_sec=90)
            start = raw.find("{")
            end = raw.rfind("}")
            if start == -1 or end == -1:
                error = "Model output did not contain a JSON edits object"
                failure_category = "Syntax / Import Error"
            else:
                parsed = json.loads(raw[start : end + 1])
                edits = parsed.get("edits") or []
                applied_count = 0
                for ed in edits:
                    rel = str(ed.get("file", "")).lstrip("/")
                    rel = rel.removeprefix("app/")
                    fp = workdir / rel
                    search = str(ed.get("search", ""))
                    replace = str(ed.get("replace", ""))
                    if fp.exists() and search:
                        content = fp.read_text(encoding="utf-8")
                        if search in content:
                            fp.write_text(content.replace(search, replace, 1), encoding="utf-8")
                            applied_count += 1
                if applied_count > 0:
                    patch_applied = True
                else:
                    error = f"0/{len(edits)} search/replace edits matched target files"
                    failure_category = "Syntax / Import Error"
        except Exception as exc:
            error = f"LLM/JSON error: {exc}"
            failure_category = "Syntax / Import Error"

        # Copy task's test_outputs.py into temp dir and grade with SWE-bench fractional rule
        test_out_dst = Path(td) / "test_outputs.py"
        shutil.copy2(task_dir / "tests" / "test_outputs.py", test_out_dst)

        p2p_rel = [nid.removeprefix("/app/") for nid in p2p_list]
        p2p_total, p2p_passed, p2p_failed = _run_pytest_node_ids(workdir, p2p_rel)
        f2p_total, f2p_passed, f2p_failed = _run_pytest_node_ids(workdir, [str(test_out_dst)])
        if f2p_total == 0:
            f2p_total = len(f2p_list)

        regression_ok = p2p_failed == 0 and p2p_total > 0
        if not regression_ok:
            reward = 0.0
            failure_category = "Edge-Case Regression"
        elif f2p_passed >= f2p_total and f2p_total > 0:
            reward = 1.0
            failure_category = "Solved"
        else:
            reward = round(f2p_passed / max(f2p_total, 1), 4)
            if f2p_passed > 0:
                failure_category = "Partial Fix"
            elif patch_applied:
                failure_category = "Contract Mismatch"

        elapsed = round(time.monotonic() - t0, 2)
        return {
            "task_slug": slug,
            "model": model,
            "evaluation_mode": "live_llm",
            "api_key_present": True,
            "patch_applied": patch_applied,
            "reward": reward,
            "regression_gate_passed": regression_ok,
            "f2p_total": f2p_total,
            "f2p_passed": f2p_passed,
            "f2p_failed": f2p_failed,
            "p2p_total": p2p_total,
            "p2p_passed": p2p_passed,
            "p2p_failed": p2p_failed,
            "ctrf_total": f2p_total + p2p_total,
            "ctrf_passed": f2p_passed + p2p_passed,
            "ctrf_failed": f2p_failed + p2p_failed,
            "failure_category": failure_category,
            "tokens": usage,
            "elapsed_sec": elapsed,
            "error": error,
        }


def main() -> int:
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY is not set in the environment.", file=sys.stderr)
        return 1

    models = list(DEFAULT_EVAL_MODELS)
    if len(sys.argv) > 1:
        models = [m.strip() for m in sys.argv[1].split(",") if m.strip()]

    ensure_repo_cloned(DEFAULT_REPO_URL, DEFAULT_CACHE_DIR)
    task_dirs = sorted(p for p in DEFAULT_TASKS_DIR.iterdir() if p.is_dir() and (p / "task.toml").exists())

    results_by_model: dict[str, list[dict[str, Any]]] = {m: [] for m in models}
    jobs = [(tdir, m) for m in models for tdir in task_dirs]
    print(f"Running live Gemini evaluation: {len(models)} models x {len(task_dirs)} tasks = {len(jobs)} trials...")

    with ThreadPoolExecutor(max_workers=4) as pool:
        fut_map = {
            pool.submit(evaluate_task_with_model, tdir, m, api_key, DEFAULT_CACHE_DIR): (tdir.name, m)
            for tdir, m in jobs
        }
        for fut in as_completed(fut_map):
            res = fut.result()
            results_by_model[res["model"]].append(res)
            print(
                f"  [{res['model']}] {res['task_slug']}: reward={res['reward']} "
                f"(F2P={res['f2p_passed']}/{res['f2p_total']} P2P={res['p2p_passed']}/{res['p2p_total']} "
                f"patch={res['patch_applied']} cat={res['failure_category']} {res['elapsed_sec']}s)"
            )

    for m in models:
        results_by_model[m].sort(key=lambda r: r["task_slug"])

    # Persist multi_model_benchmark.json and update results/report.json
    model_summaries: list[dict[str, Any]] = []
    for m in models:
        rows = results_by_model[m]
        total = len(rows)
        solved = sum(1 for r in rows if r["reward"] >= 1.0)
        mean_rew = round(sum(r["reward"] for r in rows) / max(total, 1), 4)
        ctrf_p = sum(r["ctrf_passed"] for r in rows)
        ctrf_t = sum(r["ctrf_total"] for r in rows)
        total_tok = sum(r["tokens"].get("total_tokens", 0) for r in rows)
        model_summaries.append(
            {
                "agent": f"GeminiCodingAgent ({m})",
                "model": m,
                "type": "llm_model",
                "evaluation_mode": "live_llm",
                "api_key_present": True,
                "solved": solved,
                "total": total,
                "pass_at_1": round(solved / max(total, 1), 4),
                "mean_fractional_reward": mean_rew,
                "ctrf_passed": ctrf_p,
                "ctrf_total": ctrf_t,
                "total_tokens": total_tok,
            }
        )

    bench_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "models": models,
        "summaries": model_summaries,
        "trials": results_by_model,
    }
    DEFAULT_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    (DEFAULT_RESULTS_DIR / "multi_model_benchmark.json").write_text(
        json.dumps(bench_payload, indent=2), encoding="utf-8"
    )

    # Update results/report.json with live multi-model ladder
    report_path = DEFAULT_RESULTS_DIR / "report.json"
    if report_path.exists():
        rep = json.loads(report_path.read_text(encoding="utf-8"))
        existing_matrix = rep.get("pass_at_1_matrix", [])
        oracle_row = next((r for r in existing_matrix if r.get("type") == "reference"), None)
        nop_row = next((r for r in existing_matrix if r.get("type") == "null_baseline"), None)
        new_matrix = []
        if oracle_row:
            new_matrix.append(oracle_row)
        new_matrix.extend(model_summaries)
        if nop_row:
            new_matrix.append(nop_row)
        rep["pass_at_1_matrix"] = new_matrix
        rep["multi_model_benchmark"] = {
            "generated_at": bench_payload["generated_at"],
            "models": models,
            "summaries": model_summaries,
        }
        # Attach per-task multi-model results
        by_slug: dict[str, dict[str, Any]] = {}
        for m, rows in results_by_model.items():
            for r in rows:
                by_slug.setdefault(r["task_slug"], {})[m] = r
        for t in rep.get("tasks", []):
            if t["task_slug"] in by_slug:
                t["gate3_multi_model_metrics"] = by_slug[t["task_slug"]]
        report_path.write_text(json.dumps(rep, indent=2), encoding="utf-8")

    print("\n=== LIVE MULTI-MODEL SUMMARY ===")
    for s in model_summaries:
        print(
            f"  {s['agent']}: Pass@1={s['solved']}/{s['total']} ({s['pass_at_1']*100:.1f}%) | "
            f"Mean Fractional Reward={s['mean_fractional_reward']} | CTRF={s['ctrf_passed']}/{s['ctrf_total']} | "
            f"Tokens={s['total_tokens']}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
