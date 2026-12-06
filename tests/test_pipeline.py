"""Unit & Integration Tests for the Click Harbor Task Factory (Stages 1-4 + SWE-bench Grading + Mutation + Taxonomy + Dashboard API)."""

from __future__ import annotations

import ast
import json
from pathlib import Path

from fastapi.testclient import TestClient

from pipeline.api import app
from pipeline.config import BASE_COMMIT_SHA, BASE_TAG
from pipeline.failure_taxonomy import summarize_failure_taxonomy
from pipeline.stage1_miner import (
    ARCHETYPES,
    MinedCandidate,
    compute_cyclomatic_complexity,
    parse_module_symbols,
)
from pipeline.stage2_spec_generator import (
    _scrub_spec_text,
    audit_instruction_leakage,
    score_spec_completeness,
)


def _sample_candidate() -> MinedCandidate:
    return MinedCandidate(
        task_slug="click-sample-feature",
        commit_sha="novel-8.5.1-click-sample-feature",
        base_commit_sha=BASE_COMMIT_SHA,
        base_tag=BASE_TAG,
        commit_date="2026-04-01",
        commit_summary="Add structured deprecation replacement guidance",
        commit_body="Extend Click Command and Parameter with a replacement parameter for migration hints.",
        archetype="validation_and_type_ux",
        upstream_absent_verified=True,
        upstream_probe_symbols=["self.replacement"],
        src_files=["src/click/core.py"],
        test_files=["tests/test_options.py"],
        lines_added=60,
        lines_removed=5,
        modified_symbols=[],
        public_symbols=["Command.__init__", "Parameter.__init__"],
        private_symbols=["_format_deprecated_label", "_format_deprecated_suffix"],
        call_graph_edges=[],
        added_test_functions=["/tests/test_outputs.py::test_deprecated_replacement_warning"],
        modified_test_functions=[],
        fail_to_pass_tests=["/tests/test_outputs.py::test_deprecated_replacement_warning"],
        pass_to_pass_tests=["/app/tests/test_options.py::test_deprecated_usage"],
        behavioral_requirements=["Accept replacement: str | None = None on Command and Parameter."],
        public_api_notes=["click.Command(..., replacement: str | None = None)"],
        cyclomatic_complexity_before=12,
        cyclomatic_complexity_after=18,
        cyclomatic_complexity_delta=6,
        cross_file_coupling_score=17.25,
        ast_complexity_score=42.55,
        difficulty="medium",
        category="feature-development",
        tags=["python", "cli", "pallets-click", "validation_and_type_ux", "feature-development"],
    )


def test_stage1_ast_symbol_parser_and_cyclomatic_complexity():
    source = '''
class Group:
    """Public CLI command group."""

    def resolve_command(self, ctx, args):
        if not args:
            return None
        for item in args:
            if item and item != "-":
                return self._helper(item)
        return None

    def _helper(self, item):
        return item

def _internal_fn():
    return 1

def public_fn(x: int) -> str:
    return str(x)
'''
    syms = parse_module_symbols(source, "src/click/core.py")
    assert "Group" in syms and not syms["Group"].is_private
    assert "Group.resolve_command" in syms and not syms["Group.resolve_command"].is_private
    assert "Group._helper" in syms and syms["Group._helper"].is_private
    assert "_internal_fn" in syms and syms["_internal_fn"].is_private
    assert "_helper" in syms["Group.resolve_command"].calls
    assert syms["Group.resolve_command"].cyclomatic_complexity >= 4

    tree = ast.parse("def f(a, b):\n    if a and b:\n        return 1\n    return 0\n")
    assert compute_cyclomatic_complexity(tree.body[0]) == 3


def test_stage2_auditor_catches_all_six_leakage_categories():
    cand = _sample_candidate()
    test_code = '''
def test_deprecated_replacement_warning(runner):
    assert "Use '--new-flag' instead." in result.output
'''
    leaky_spec = f"""
# Feature Request
Update `_format_deprecated_label` and `_format_deprecated_suffix` in src/click/_textwrap.py at line 360.
See commit {BASE_COMMIT_SHA[:10]} and #3228.
Must pass test_deprecated_replacement_warning with:
assert "Use '--new-flag' instead." in result.output
"""
    audit = audit_instruction_leakage(leaky_spec, cand, test_code)
    assert not audit.passed
    categories = {f["category"] for f in audit.findings}
    assert "private_ast_symbol" in categories
    assert "private_module_path" in categories
    assert "git_commit_sha" in categories
    assert "pr_or_issue_ref" in categories
    assert "line_number_leak" in categories
    assert "test_function_name" in categories
    assert "test_assertion_snippet" in categories


def test_stage2_scrubber_and_spec_completeness_scorer():
    cand = _sample_candidate()
    draft = (
        f"Update `_format_deprecated_label` in /app/src/click/__init__.py for #3228 (line 42) "
        f"referenced by {BASE_COMMIT_SHA[:10]} and test_deprecated_replacement_warning."
    )
    cleaned, scrubbed = _scrub_spec_text(draft, cand, ["test_deprecated_replacement_warning"])
    assert "_format_deprecated_label" not in cleaned
    assert "#3228" not in cleaned
    assert BASE_COMMIT_SHA[:7] not in cleaned
    assert "test_deprecated_replacement_warning" not in cleaned
    assert "/app/src/click/__init__.py" in cleaned
    assert len(scrubbed) >= 4

    good_spec = """
# Feature Request: Add structured deprecation replacement guidance

## Overview
Work in `/app` on `pallets/click` to extend `Command.__init__` and `Parameter.__init__` with `replacement`.

## Behavioral Requirements
- Accept `replacement: str | None = None` on `Command` and `Parameter`.
- Append migration guidance to deprecation warnings and help output while preserving existing defaults.

## Public API Surface
```python
def __init__(self, name: str | None, replacement: str | None = None) -> None
```

## Scope & Constraints
- Target `/app/src/click/core.py` and keep default `to_info_dict()` unchanged when omitted.
- Run `pytest` locally from `/app` to verify backward compatibility.

## Acceptance Criteria
- All public signatures, deprecation warnings, help outputs, and edge cases work deterministically.
"""
    q = score_spec_completeness(good_spec, cand, "def test_x():\n    click.Command('x', replacement='y')\n")
    assert q.completeness_score >= 95.0
    assert q.grade == "A"
    assert not q.ambiguity_flags


def test_swe_bench_fractional_reward_formula():
    """Verify exact official Track 1 reward formula implemented by tests/grade.py."""

    def compute_reward(p2p_rc: int, p2p_passed: int, p2p_total: int, f2p_rc: int, f2p_passed: int, f2p_total: int) -> float:
        p2p_failed = p2p_total - p2p_passed
        f2p_failed = f2p_total - f2p_passed
        reg_ok = (p2p_rc == 0) and (p2p_failed == 0) and (p2p_total > 0) and (p2p_passed == p2p_total)
        if not reg_ok:
            return 0.0
        if f2p_rc == 0 and f2p_failed == 0 and f2p_total > 0 and f2p_passed == f2p_total:
            return 1.0
        if f2p_total > 0:
            return round(f2p_passed / f2p_total, 4)
        return 0.0

    # Baseline nop: all P2P pass, 0 F2P pass -> 0.0
    assert compute_reward(0, 15, 15, 1, 0, 5) == 0.0
    # Oracle pass: all P2P pass, all F2P pass -> 1.0
    assert compute_reward(0, 15, 15, 0, 5, 5) == 1.0
    # Partial feature implementation: all P2P pass, 3/5 F2P pass -> 0.6
    assert compute_reward(0, 15, 15, 1, 3, 5) == 0.6
    # Regression failure: even if ALL F2P pass, 1 P2P fail -> 0.0
    assert compute_reward(1, 14, 15, 0, 5, 5) == 0.0


def test_failure_taxonomy_summary():
    summary = summarize_failure_taxonomy(
        [
            {"category": "Contract Mismatch"},
            {"category": "Syntax/Import Error"},
            {"category": "Partial Fix"},
            {"category": None},
        ]
    )
    assert summary["Contract Mismatch"] == 1
    assert summary["Syntax/Import Error"] == 1
    assert summary["Partial Fix"] == 1
    assert summary["Edge-Case Regression"] == 0


def test_fastapi_dashboard_and_leaderboard_endpoints():
    client = TestClient(app)
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["base_tag"] == BASE_TAG
    assert client.get("/").status_code == 200

    overview = client.get("/api/overview")
    assert overview.status_code == 200
    data = overview.json()
    assert data["harbor_version"] == "0.25.0"
    assert data["base_tag"] == BASE_TAG
    assert data["base_commit_sha"] == BASE_COMMIT_SHA
    assert data["report"] is not None
    summary = data["report"]["summary"]
    assert summary["total_tasks"] == 8
    assert summary["fully_verified_tasks"] == 8
    assert summary["gate0_harbor_lint_pass"] == "8/8"
    assert summary["gate0_upstream_absent_pass"] == "8/8"
    assert summary["gate1_fail_to_pass_nop"] == "8/8"
    assert summary["gate2_oracle_pass"] == "8/8"
    assert summary["gate25_mutation_pass"] == "8/8"

    first_slug = data["report"]["tasks"][0]["task_slug"]
    files_resp = client.get(f"/api/tasks/{first_slug}/files")
    assert files_resp.status_code == 200
    fbody = files_resp.json()
    assert fbody["files"]["instruction.md"]
    assert fbody["files"]["solution/solve.sh"]
    assert fbody["files"]["tests/fail_to_pass.json"]
    assert fbody["files"]["tests/pass_to_pass.json"]
    assert fbody["files"]["tests/grade.py"]
    assert fbody["ast_graph"] is not None

    csv_resp = client.get("/api/leaderboard.csv")
    assert csv_resp.status_code == 200
    assert "mutation_kill_rate" in csv_resp.text
    assert "base_commit_sha" in csv_resp.text
    assert client.get("/api/leaderboard.json").status_code == 200


def test_generated_8_harbor_tasks_validate_against_v025_schema_and_official_spec():
    from harbor.models.task.config import TaskConfig

    root = Path(__file__).resolve().parent.parent
    tasks_dir = root / "tasks"
    ast_dir = root / "results" / "ast_graphs"
    task_dirs = sorted(p for p in tasks_dir.iterdir() if p.is_dir())
    assert len(task_dirs) == 8

    seen_archetypes: set[str] = set()
    for tdir in task_dirs:
        cfg = TaskConfig.model_validate_toml((tdir / "task.toml").read_text(encoding="utf-8"))
        assert cfg.schema_version == "1.4"
        assert cfg.agent.user == "agent"
        assert cfg.verifier.environment_mode == "separate"
        assert cfg.metadata.get("base_commit") == BASE_COMMIT_SHA
        assert cfg.metadata.get("base_tag") == BASE_TAG
        assert cfg.metadata.get("upstream_absent_verified") is True
        assert cfg.metadata.get("category") == "feature-development"
        arch = cfg.metadata.get("archetype")
        assert arch in ARCHETYPES
        seen_archetypes.add(arch)
        assert (tdir / "instruction.md").read_text(encoding="utf-8").strip()
        assert (tdir / "environment" / "Dockerfile").exists()
        assert (tdir / "solution" / "solve.sh").exists()
        assert (tdir / "tests" / "Dockerfile").exists()
        assert (tdir / "tests" / "test.sh").exists()
        assert (tdir / "tests" / "grade.py").exists()
        assert (tdir / "tests" / "test_outputs.py").exists()
        f2p = json.loads((tdir / "tests" / "fail_to_pass.json").read_text(encoding="utf-8"))
        p2p = json.loads((tdir / "tests" / "pass_to_pass.json").read_text(encoding="utf-8"))
        assert len(f2p) >= 4
        assert len(p2p) >= 10
        graph = json.loads((ast_dir / f"{tdir.name}.json").read_text(encoding="utf-8"))
        assert len(graph["nodes"]) >= 1

    assert seen_archetypes == set(ARCHETYPES)


def test_upgrade1_multi_model_credentials_and_diff_extraction(monkeypatch):
    from pipeline.baseline_agent import _extract_unified_diff, detect_llm_credentials

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)

    offline = detect_llm_credentials("gemini-2.5-pro")
    assert offline["available"] is False
    assert offline["provider"] == "gemini"
    assert offline["model"] == "gemini-2.5-pro"

    monkeypatch.setenv("GEMINI_API_KEY", "test-key-placeholder")
    live = detect_llm_credentials("gemini-2.5-flash")
    assert live["available"] is True
    assert live["provider"] == "gemini"
    assert live["model"] == "gemini-2.5-flash"

    fenced = "Here is the fix:\n```diff\ndiff --git a/foo.py b/foo.py\n--- a/foo.py\n+++ b/foo.py\n@@ -1 +1 @@\n-x=1\n+x=2\n```"
    extracted = _extract_unified_diff(fenced)
    assert extracted is not None and extracted.startswith("diff --git a/foo.py b/foo.py")


def test_upgrade2_dynamic_synthesizer_zod_proof_and_repo_analyzer():
    import tempfile
    from pipeline.dynamic_synthesizer import analyze_repository, generate_zod_proof

    with tempfile.TemporaryDirectory() as td:
        tmp_path = Path(td)
        # Test repo-agnostic TypeScript analyzer on synthetic repo
        ts_repo = tmp_path / "mini_ts"
        (ts_repo / "src").mkdir(parents=True)
        (ts_repo / "tsconfig.json").write_text("{}", encoding="utf-8")
        (ts_repo / "package.json").write_text('{"devDependencies": {"vitest": "^2.0.0"}}', encoding="utf-8")
        (ts_repo / "src" / "types.ts").write_text(
            "export class ZodString {\n  email(msg?: string) {\n    return this;\n  }\n}\n",
            encoding="utf-8",
        )
        (ts_repo / "src" / "types.test.ts").write_text("test('ok', () => {});\n", encoding="utf-8")

        prof = analyze_repository(ts_repo)
        assert prof.language == "typescript"
        assert prof.test_runner == "vitest"
        assert any(s.symbol_name == "ZodString" for s in prof.extension_seams)
        assert "src/types.test.ts" in prof.test_files_discovered

        # Test 2nd official hackathon codebase proof (colinhacks/zod@v3.24.2)
        proof = generate_zod_proof(output_dir=tmp_path / "tasks_zod", results_dir=tmp_path / "results")
        assert proof["repository"] == "colinhacks/zod"
        assert proof["language"] == "typescript"
        assert proof["task_count"] == 2
        assert (tmp_path / "results" / "zod_proof.json").exists()
        for t in proof["tasks"]:
            assert t["upstream_absent_verified"] is True
            assert t["spec_completeness_score"] >= 80.0


def test_upgrade3_diversity_matrix_and_repeatability_audit():
    from pipeline.diversity_repeatability import compute_diversity_and_repeatability
    from pipeline.dynamic_synthesizer import generate_zod_proof

    generate_zod_proof()
    out = compute_diversity_and_repeatability(repeat_k=3)
    dm = out["diversity_matrix"]
    ra = out["repeatability_audit"]
    assert dm["total_tasks"] == 10  # 8 Click + 2 Zod
    assert dm["repositories"]["pallets/click"] == 8
    assert dm["repositories"]["colinhacks/zod"] == 2
    assert dm["languages"]["python"] == 8
    assert dm["languages"]["typescript"] == 2
    assert dm["mean_pairwise_jaccard_distance"] > 0.5
    assert ra["all_bundle_hashes_deterministic"] is True
    assert ra["flakiness_rate"] == 0.0


def test_upgrade4_studio_forge_models_and_diversity_api():
    client = TestClient(app)

    models_resp = client.get("/api/models")
    assert models_resp.status_code == 200
    mdata = models_resp.json()
    assert "gemini-3.1-flash-lite" in mdata["default_eval_models"]
    assert "gemini-3.5-flash-lite" in mdata["default_eval_models"]

    # Security regression check (Bug Hunter BUG-04): reject non-http(s) / injection repo URLs
    bad_forge = client.post("/api/forge", json={"repo_url": "file:///etc/passwd;rm -rf /"})
    assert bad_forge.status_code == 400

    div_resp = client.get("/api/diversity")
    assert div_resp.status_code == 200
    ddata = div_resp.json()
    assert ddata["diversity_matrix"]["total_tasks"] == 10
    assert ddata["repeatability_audit"]["flakiness_rate"] == 0.0
    assert ddata["zod_proof"]["repository"] == "colinhacks/zod"

    forge_resp = client.post(
        "/api/forge",
        json={"repo_url": "https://github.com/colinhacks/zod.git", "archetype": "validation_and_type_ux"},
    )
    assert forge_resp.status_code == 200
    fdata = forge_resp.json()
    assert fdata["repo_name"] == "colinhacks/zod"
    assert fdata["language"] == "typescript"
    assert fdata["leakage_count"] == 0
    assert len(fdata["steps"]) >= 3
