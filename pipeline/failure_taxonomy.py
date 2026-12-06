"""Automated Agent Failure Taxonomy Classifier.

Classifies failed agent/baseline Harbor trials into 4 structured engineering
failure categories by inspecting CTRF test reports (`ctrf.json`), pytest stdout
(`test-stdout.txt`), and agent trajectories (`baseline_trajectory.json`):

  1. `Syntax/Import Error`   — SyntaxError, IndentationError, ImportError, or
                               missing module-level attribute/export.
  2. `Contract Mismatch`     — TypeError (unexpected keyword/arg mismatch),
                               missing method/class, or wrong exception class.
  3. `Edge-Case Regression`  — Regression guard tests broke or specific edge
                               case formatting/behavior assertion failed after
                               editing code.
  4. `Partial Fix`           — Some target tests pass while others remain
                               failing, or agent modified files without
                               completing all requirements.
"""

from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

TAXONOMY_CATEGORIES = (
    "Syntax/Import Error",
    "Contract Mismatch",
    "Edge-Case Regression",
    "Partial Fix",
)

_SYNTAX_IMPORT_RE = re.compile(
    r"(?:SyntaxError|IndentationError|ImportError|ModuleNotFoundError|"
    r"AttributeError:\s*module\s+['\"]click['\"]\s+has\s+no\s+attribute|"
    r"AttributeError:\s*[A-Z][A-Za-z0-9_]+)",
    re.IGNORECASE,
)
_CONTRACT_MISMATCH_RE = re.compile(
    r"(?:TypeError:.*(?:unexpected keyword argument|positional argument|missing \d+ required)|"
    r"AttributeError:.*object has no attribute|"
    r"DID NOT RAISE|AssertionError:.*(?:No such command|No such option|Did you mean|Positional arguments|env var:))",
    re.IGNORECASE,
)


@dataclass
class FailureClassification:
    """Structured failure taxonomy verdict for a Harbor trial."""

    category: str | None  # None when trial succeeded (reward >= 1.0)
    confidence: float
    reason: str
    failed_tests: list[str]
    regression_broken: bool
    agent_edited_files: bool


def classify_trial_failure(
    trial_dir: Path,
    reward: float | None,
) -> FailureClassification:
    """Analyze a Harbor trial directory and classify why an agent failed."""
    if reward is not None and reward >= 1.0:
        return FailureClassification(
            category=None,
            confidence=1.0,
            reason="All verifier tests passed (reward=1.0).",
            failed_tests=[],
            regression_broken=False,
            agent_edited_files=True,
        )

    ctrf_path = trial_dir / "verifier" / "ctrf.json"
    ctrf_p2p_path = trial_dir / "verifier" / "ctrf_p2p.json"
    stdout_path = trial_dir / "verifier" / "test-stdout.txt"
    trace_path = trial_dir / "agent" / "baseline_trajectory.json"

    stdout_text = stdout_path.read_text(encoding="utf-8", errors="replace") if stdout_path.exists() else ""

    failed_tests: list[str] = []
    passed_tests: list[str] = []
    failure_traces: list[str] = []
    p2p_failed_tests: list[str] = []

    if ctrf_p2p_path.exists():
        try:
            p2p_ctrf = json.loads(ctrf_p2p_path.read_text(encoding="utf-8"))
            for t in (p2p_ctrf.get("results") or {}).get("tests") or []:
                name = str(t.get("name", ""))
                status = str(t.get("status", ""))
                if status == "failed":
                    p2p_failed_tests.append(name)
                    failed_tests.append(name)
                    msg = str(t.get("message") or "")
                    tr = str(t.get("trace") or "")
                    failure_traces.append(f"{msg}\n{tr}")
        except Exception:
            pass

    if ctrf_path.exists():
        try:
            ctrf = json.loads(ctrf_path.read_text(encoding="utf-8"))
            for t in (ctrf.get("results") or {}).get("tests") or []:
                name = str(t.get("name", ""))
                status = str(t.get("status", ""))
                if status == "passed":
                    passed_tests.append(name)
                elif status == "failed":
                    failed_tests.append(name)
                    msg = str(t.get("message") or "")
                    tr = str(t.get("trace") or "")
                    failure_traces.append(f"{msg}\n{tr}")
        except Exception:
            pass

    agent_edited = False
    if trace_path.exists():
        try:
            tr = json.loads(trace_path.read_text(encoding="utf-8"))
            agent_edited = bool((tr.get("diff_stat") or "").strip())
        except Exception:
            pass

    combined = "\n".join(failure_traces) + "\n" + stdout_text
    regression_broken = bool(p2p_failed_tests) or any("test_regression_" in name for name in failed_tests)
    non_regression_passed = [n for n in passed_tests if "test_regression_" not in n]
    non_regression_failed = [n for n in failed_tests if "test_regression_" not in n and n not in p2p_failed_tests]

    # 1. Syntax / Import / Missing Public Export
    if _SYNTAX_IMPORT_RE.search(combined):
        m = _SYNTAX_IMPORT_RE.search(combined)
        return FailureClassification(
            category="Syntax/Import Error",
            confidence=0.95,
            reason=f"Detected import/syntax/export error: {m.group(0) if m else 'import failure'}",
            failed_tests=failed_tests,
            regression_broken=regression_broken,
            agent_edited_files=agent_edited,
        )

    # 2. Regression Guard Broken -> Edge-Case Regression
    if regression_broken:
        return FailureClassification(
            category="Edge-Case Regression",
            confidence=0.95,
            reason="Core Click regression guard test(s) failed after agent changes.",
            failed_tests=failed_tests,
            regression_broken=True,
            agent_edited_files=agent_edited,
        )

    # 3. Public API Contract / Signature / Output Format Mismatch
    if _CONTRACT_MISMATCH_RE.search(combined):
        m = _CONTRACT_MISMATCH_RE.search(combined)
        return FailureClassification(
            category="Contract Mismatch",
            confidence=0.93,
            reason=f"Public API signature or CLI output contract mismatch ({m.group(0)[:85] if m else 'contract mismatch'}).",
            failed_tests=failed_tests,
            regression_broken=False,
            agent_edited_files=agent_edited,
        )

    # 4. Partial Fix (agent edited code and passed some target behavioral tests while others failed)
    if agent_edited and non_regression_passed and non_regression_failed:
        return FailureClassification(
            category="Partial Fix",
            confidence=0.88,
            reason=(
                f"Agent edited files and passed {len(non_regression_passed)} target test(s), "
                f"while {len(non_regression_failed)} target test(s) still failed."
            ),
            failed_tests=failed_tests,
            regression_broken=False,
            agent_edited_files=agent_edited,
        )

    # 5. Edge-Case Regression / Behavioral Assertion Mismatch
    return FailureClassification(
        category="Edge-Case Regression",
        confidence=0.86,
        reason=(
            f"{len(failed_tests)} behavioral/edge-case test assertion(s) failed "
            f"(agent_edited={agent_edited})."
        ),
        failed_tests=failed_tests,
        regression_broken=False,
        agent_edited_files=agent_edited,
    )


def summarize_failure_taxonomy(classifications: list[dict[str, Any]]) -> dict[str, int]:
    """Aggregate failure counts across all 4 canonical taxonomy categories."""
    counts = {cat: 0 for cat in TAXONOMY_CATEGORIES}
    for item in classifications:
        cat = item.get("category")
        if cat in counts:
            counts[cat] += 1
    return counts


def classification_to_dict(c: FailureClassification) -> dict[str, Any]:
    return asdict(c)
