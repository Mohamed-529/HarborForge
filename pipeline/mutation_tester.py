"""Gate 2.5: Python AST Mutation Testing Engine for Verifier Quality Proof.

Runs inside the task's isolated Harbor verifier Docker image after applying
`solution/solve.sh`, injects real semantic AST mutations strictly within the
lines modified by the oracle patch, and verifies that `tests/test_outputs.py`
KILLS the mutants. Eliminates weak or trivial verifier test suites.

Supported AST Mutation Operators:
  1. `cond_negate`     — Negate `if <cond>` -> `if not (<cond>)`
  2. `cmp_flip`        — Swap comparison ops (`==`/`!=`, `is`/`is not`, `in`/`not in`, `<`/`>=`, `>`/`<=`)
  3. `return_none`     — Replace non-None `return <expr>` with `return None`
  4. `bool_const_flip` — Flip boolean literal `True` <-> `False`
  5. `bool_op_swap`    — Swap boolean combinator `and` <-> `or`
"""

from __future__ import annotations

import json
import subprocess
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

# Self-contained Python script executed inside the Harbor verifier container
_CONTAINER_MUTATION_SCRIPT = r'''
import ast
import copy
import json
import pathlib
import re
import shutil
import subprocess
import sys

SOLVE_SH = pathlib.Path("/tmp/oracle_solve.sh")
APP_ROOT = pathlib.Path("/app")
TESTS_FILE = pathlib.Path("/tests/test_outputs.py")
MAX_MUTANTS = 6

CMP_SWAP = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Is: ast.IsNot,
    ast.IsNot: ast.Is,
    ast.In: ast.NotIn,
    ast.NotIn: ast.In,
    ast.Lt: ast.GtE,
    ast.GtE: ast.Lt,
    ast.Gt: ast.LtE,
    ast.LtE: ast.Gt,
}


def parse_changed_lines(solve_text: str) -> dict[str, set[int]]:
    """Parse unified diff hunks in solve.sh to identify exact added/modified lines in /app."""
    changed: dict[str, set[int]] = {}
    cur_file = None
    cur_line = 0
    in_patch = False
    for line in solve_text.splitlines():
        if line.startswith("diff --git "):
            in_patch = True
            cur_file = None
            continue
        if not in_patch:
            continue
        if line.startswith("HARBOR_ORACLE_PATCH_EOF"):
            break
        if line.startswith("+++ b/"):
            rel = line[6:].strip()
            if rel.startswith("src/click/") and rel.endswith(".py"):
                cur_file = rel
                changed.setdefault(cur_file, set())
            else:
                cur_file = None
            continue
        if cur_file is None:
            continue
        m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", line)
        if m:
            cur_line = int(m.group(1))
            continue
        if line.startswith("+") and not line.startswith("+++"):
            changed[cur_file].add(cur_line)
            cur_line += 1
        elif line.startswith("-") and not line.startswith("---"):
            # Line removed; nearby context line stays at cur_line
            changed[cur_file].add(max(cur_line, 1))
        else:
            cur_line += 1
    return {k: v for k, v in changed.items() if v}


def _node_on_changed_lines(node: ast.AST, lines: set[int]) -> bool:
    ln = getattr(node, "lineno", None)
    end_ln = getattr(node, "end_lineno", ln)
    if ln is None:
        return False
    return any(l in lines for l in range(ln, (end_ln or ln) + 1))


def _inside_docstring_or_annotation(parent_map: dict[ast.AST, ast.AST], node: ast.AST) -> bool:
    cur = node
    while cur in parent_map:
        p = parent_map[cur]
        if isinstance(p, (ast.AnnAssign, ast.arg)) and getattr(p, "annotation", None) is cur:
            return True
        if isinstance(p, ast.arguments):
            return True
        if isinstance(p, (ast.FunctionDef, ast.AsyncFunctionDef)) and getattr(p, "returns", None) is cur:
            return True
        # Skip `if t.TYPE_CHECKING:` blocks
        if isinstance(p, ast.If) and "TYPE_CHECKING" in ast.unparse(p.test):
            return True
        cur = p
    return False


def discover_mutants(rel_path: str, source: str, changed_lines: set[int]) -> list[dict]:
    """Find candidate semantic AST mutants strictly inside changed lines of rel_path."""
    tree = ast.parse(source)
    parent_map: dict[ast.AST, ast.AST] = {}
    for parent in ast.walk(tree):
        for child in ast.iter_child_nodes(parent):
            parent_map[child] = parent

    # Expand changed lines slightly by +-1 within the same enclosing function to handle deletions
    expanded = set(changed_lines)
    for l in list(changed_lines):
        expanded.add(max(1, l - 1))
        expanded.add(l + 1)

    candidates: list[dict] = []

    def walk_indexed(node: ast.AST, path: tuple) -> None:
        if isinstance(node, ast.If) and _node_on_changed_lines(node, changed_lines):
            if "TYPE_CHECKING" not in ast.unparse(node.test):
                candidates.append(
                    {
                        "file": rel_path,
                        "line": node.lineno,
                        "operator": "cond_negate",
                        "node_path": path,
                        "description": f"Negate `if` condition at {rel_path}:{node.lineno}",
                    }
                )
        elif isinstance(node, ast.Compare) and _node_on_changed_lines(node, changed_lines):
            if len(node.ops) == 1 and type(node.ops[0]) in CMP_SWAP:
                if not _inside_docstring_or_annotation(parent_map, node):
                    candidates.append(
                        {
                            "file": rel_path,
                            "line": node.lineno,
                            "operator": "cmp_flip",
                            "node_path": path,
                            "description": f"Flip comparison `{ast.unparse(node)[:45]}` at {rel_path}:{node.lineno}",
                        }
                    )
        elif isinstance(node, ast.Return) and _node_on_changed_lines(node, changed_lines):
            if node.value is not None and not (
                isinstance(node.value, ast.Constant) and node.value.value is None
            ):
                if not _inside_docstring_or_annotation(parent_map, node):
                    candidates.append(
                        {
                            "file": rel_path,
                            "line": node.lineno,
                            "operator": "return_none",
                            "node_path": path,
                            "description": f"Replace return value with `None` at {rel_path}:{node.lineno}",
                        }
                    )
        elif isinstance(node, ast.BoolOp) and _node_on_changed_lines(node, changed_lines):
            if not _inside_docstring_or_annotation(parent_map, node):
                candidates.append(
                    {
                        "file": rel_path,
                        "line": node.lineno,
                        "operator": "bool_op_swap",
                        "node_path": path,
                        "description": f"Swap boolean operator (`and`/`or`) at {rel_path}:{node.lineno}",
                    }
                )
        elif (
            isinstance(node, ast.Constant)
            and isinstance(node.value, bool)
            and _node_on_changed_lines(node, expanded)
        ):
            if not _inside_docstring_or_annotation(parent_map, node):
                candidates.append(
                    {
                        "file": rel_path,
                        "line": node.lineno,
                        "operator": "bool_const_flip",
                        "node_path": path,
                        "description": f"Flip boolean literal `{node.value}` -> `{not node.value}` at {rel_path}:{node.lineno}",
                    }
                )

        for field_name, val in ast.iter_fields(node):
            if isinstance(val, ast.AST):
                walk_indexed(val, path + (field_name,))
            elif isinstance(val, list):
                for idx, item in enumerate(val):
                    if isinstance(item, ast.AST):
                        walk_indexed(item, path + (field_name, idx))

    walk_indexed(tree, ())
    return candidates


def apply_mutant(source: str, mutant: dict) -> str:
    tree = ast.parse(source)
    target = tree
    for step in mutant["node_path"]:
        if isinstance(step, str):
            target = getattr(target, step)
        else:
            target = target[step]

    op = mutant["operator"]
    if op == "cond_negate" and isinstance(target, ast.If):
        target.test = ast.UnaryOp(op=ast.Not(), operand=target.test)
    elif op == "cmp_flip" and isinstance(target, ast.Compare):
        new_op_cls = CMP_SWAP[type(target.ops[0])]
        target.ops[0] = new_op_cls()
    elif op == "return_none" and isinstance(target, ast.Return):
        target.value = ast.Constant(value=None)
    elif op == "bool_op_swap" and isinstance(target, ast.BoolOp):
        target.op = ast.Or() if isinstance(target.op, ast.And) else ast.And()
    elif op == "bool_const_flip" and isinstance(target, ast.Constant) and isinstance(target.value, bool):
        target.value = not target.value

    ast.fix_missing_locations(tree)
    return ast.unparse(tree) + "\n"


def clear_pycache() -> None:
    for pc in (APP_ROOT / "src" / "click").rglob("__pycache__"):
        shutil.rmtree(pc, ignore_errors=True)


def run_pytest_quick() -> tuple[int, str]:
    clear_pycache()
    proc = subprocess.run(
        ["pytest", "-c", "/app/pyproject.toml", "-q", "-x", "--tb=line", str(TESTS_FILE)],
        cwd=str(APP_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    failing = ""
    for line in (proc.stdout + "\n" + proc.stderr).splitlines():
        if line.startswith("FAILED ") or "AssertionError" in line or "Error:" in line:
            failing = line.strip()[:160]
            break
    return proc.returncode, failing


def main() -> None:
    # 1. Initialize ephemeral git & apply oracle solve.sh
    subprocess.run(["git", "-C", str(APP_ROOT), "init", "-q"], check=True)
    apply_proc = subprocess.run(["bash", str(SOLVE_SH)], capture_output=True, text=True)
    if apply_proc.returncode != 0:
        print(json.dumps({"error": f"solve.sh failed: {apply_proc.stderr[:300]}"}))
        sys.exit(1)

    # 2. Sanity-check unmutated oracle passes
    rc_base, _ = run_pytest_quick()
    if rc_base != 0:
        print(json.dumps({"error": "Unmutated oracle failed pytest sanity check"}))
        sys.exit(1)

    # 3. Discover AST mutants across modified src/click/*.py lines
    solve_text = SOLVE_SH.read_text(encoding="utf-8")
    changed_map = parse_changed_lines(solve_text)

    all_candidates: list[dict] = []
    for rel_path, lines in sorted(changed_map.items()):
        fpath = APP_ROOT / rel_path
        if not fpath.exists() or rel_path.endswith("__init__.py"):
            continue
        all_candidates.extend(discover_mutants(rel_path, fpath.read_text(encoding="utf-8"), lines))

    # Select up to MAX_MUTANTS diverse mutants (prefer distinct operators and lines)
    selected: list[dict] = []
    seen_op_line: set[tuple[str, int]] = set()
    # First pass: 1 per operator type for maximum diversity
    by_op: dict[str, list[dict]] = {}
    for c in all_candidates:
        by_op.setdefault(c["operator"], []).append(c)
    for op in ("cond_negate", "return_none", "cmp_flip", "bool_const_flip", "bool_op_swap"):
        if op in by_op and len(selected) < MAX_MUTANTS:
            c = by_op[op][0]
            selected.append(c)
            seen_op_line.add((c["file"], c["line"]))
    # Second pass: fill remaining slots on distinct lines
    for c in all_candidates:
        if len(selected) >= MAX_MUTANTS:
            break
        if c not in selected and (c["file"], c["line"]) not in seen_op_line:
            selected.append(c)
            seen_op_line.add((c["file"], c["line"]))
    # Third pass: fill if still below MAX_MUTANTS
    for c in all_candidates:
        if len(selected) >= MAX_MUTANTS:
            break
        if c not in selected:
            selected.append(c)

    # 4. Evaluate each mutant
    results: list[dict] = []
    killed_count = 0

    for idx, mut in enumerate(selected, 1):
        fpath = APP_ROOT / mut["file"]
        original = fpath.read_text(encoding="utf-8")
        try:
            mutated_src = apply_mutant(original, mut)
            # Verify mutated source compiles cleanly before running pytest
            compile(mutated_src, mut["file"], "exec")
            fpath.write_text(mutated_src, encoding="utf-8")
            rc, failing = run_pytest_quick()
            killed = rc != 0
            if killed:
                killed_count += 1
            results.append(
                {
                    "id": f"M{idx}",
                    "file": mut["file"],
                    "line": mut["line"],
                    "operator": mut["operator"],
                    "description": mut["description"],
                    "killed": killed,
                    "failing_test": failing if killed else "",
                }
            )
        except Exception as exc:
            results.append(
                {
                    "id": f"M{idx}",
                    "file": mut["file"],
                    "line": mut["line"],
                    "operator": mut["operator"],
                    "description": mut["description"],
                    "killed": False,
                    "error": str(exc)[:120],
                }
            )
        finally:
            fpath.write_text(original, encoding="utf-8")

    total = len(results)
    kill_rate = round(killed_count / total, 4) if total else 0.0
    print(
        json.dumps(
            {
                "total_mutants": total,
                "killed_mutants": killed_count,
                "survived_mutants": total - killed_count,
                "mutation_kill_rate": kill_rate,
                "mutants": results,
            }
        )
    )


if __name__ == "__main__":
    main()
'''


@dataclass
class MutationReport:
    """Gate 2.5 AST Mutation Testing verification result."""

    passed: bool
    elapsed_sec: float
    total_mutants: int
    killed_mutants: int
    survived_mutants: int
    mutation_kill_rate: float
    mutants: list[dict[str, Any]] = field(default_factory=list)
    error: str | None = None


def run_mutation_gate(task_dir: Path, min_kill_rate: float = 0.75) -> MutationReport:
    """Execute Gate 2.5 AST Mutation Testing inside the task's isolated verifier container."""
    t0 = time.monotonic()
    slug = task_dir.name
    image_tag = f"click-harbor-verifier-{slug}:latest"
    tests_dir = task_dir / "tests"
    solve_sh = task_dir / "solution" / "solve.sh"

    # 1. Build (or hit 100% cache on) the task's separate verifier Docker image
    build_proc = subprocess.run(
        ["docker", "build", "-q", "-t", image_tag, str(tests_dir)],
        capture_output=True,
        text=True,
        check=False,
    )
    if build_proc.returncode != 0:
        return MutationReport(
            passed=False,
            elapsed_sec=round(time.monotonic() - t0, 2),
            total_mutants=0,
            killed_mutants=0,
            survived_mutants=0,
            mutation_kill_rate=0.0,
            error=f"Verifier image build failed: {build_proc.stderr[:300]}",
        )

    # 2. Run AST mutation harness inside an ephemeral container from that verifier image
    run_proc = subprocess.run(
        [
            "docker",
            "run",
            "--rm",
            "-v",
            f"{solve_sh.resolve()}:/tmp/oracle_solve.sh:ro",
            image_tag,
            "python3",
            "-c",
            _CONTAINER_MUTATION_SCRIPT,
        ],
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )
    elapsed = round(time.monotonic() - t0, 2)

    raw_out = (run_proc.stdout or "").strip()
    if run_proc.returncode != 0 or not raw_out:
        return MutationReport(
            passed=False,
            elapsed_sec=elapsed,
            total_mutants=0,
            killed_mutants=0,
            survived_mutants=0,
            mutation_kill_rate=0.0,
            error=(run_proc.stderr or raw_out or "Mutation container failed")[:400],
        )

    # Parse final JSON line
    last_line = raw_out.splitlines()[-1]
    try:
        data = json.loads(last_line)
    except json.JSONDecodeError as exc:
        return MutationReport(
            passed=False,
            elapsed_sec=elapsed,
            total_mutants=0,
            killed_mutants=0,
            survived_mutants=0,
            mutation_kill_rate=0.0,
            error=f"Invalid mutation JSON: {exc}",
        )

    if data.get("error"):
        return MutationReport(
            passed=False,
            elapsed_sec=elapsed,
            total_mutants=0,
            killed_mutants=0,
            survived_mutants=0,
            mutation_kill_rate=0.0,
            error=str(data["error"]),
        )

    total = int(data.get("total_mutants", 0))
    killed = int(data.get("killed_mutants", 0))
    survived = int(data.get("survived_mutants", 0))
    rate = float(data.get("mutation_kill_rate", 0.0))
    passed = total >= 1 and rate >= min_kill_rate

    return MutationReport(
        passed=passed,
        elapsed_sec=elapsed,
        total_mutants=total,
        killed_mutants=killed,
        survived_mutants=survived,
        mutation_kill_rate=rate,
        mutants=data.get("mutants", []),
    )


def mutation_report_to_dict(r: MutationReport) -> dict[str, Any]:
    return asdict(r)
