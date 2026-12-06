"""Stage 1: Python AST Analyzer, Novel Feature Synthesizer & Complexity Calibrator.

Targets a single verified stable release commit of `pallets/click` (`8.5.1`,
SHA `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), analyzes the Python AST across
`src/click/*.py`, synthesizes 8 substantively different non-upstream feature
development tasks balanced across 4 behavioral archetypes:
  1. `option_and_param_rules`        — Option mutual exclusion & dependency rules
  2. `parser_and_group_rules`        — Group command aliases & default subcommand dispatch
  3. `validation_and_type_ux`        — RegexParamType & deprecation replacement guidance
  4. `formatting_and_output_layout`  — Machine-readable `--help-json` & CliRunner JSON result

Computes real McCabe cyclomatic complexity deltas (ΔCC), AST call-graph edges,
and cross-file coupling scores to calibrate difficulty (`easy`, `medium`, `hard`),
proves upstream non-existence against both `8.5.1` and `HEAD`, and exports
per-task AST dependency graphs under `results/ast_graphs/`.
"""

from __future__ import annotations

import ast
import json
import textwrap
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import git

from pipeline.config import PipelineConfig
from pipeline.feature_synthesizer import (
    ARCHETYPES,
    SynthesizedFeature,
    synthesize_novel_features,
)


@dataclass
class SymbolNode:
    """AST representation of a class, function, or method in src/click."""

    file_path: str
    qualified_name: str
    kind: str  # "class" | "function" | "method"
    is_private: bool
    lineno: int
    end_lineno: int
    signature: str
    cyclomatic_complexity: int = 1
    docstring: str | None = None
    calls: list[str] = field(default_factory=list)


@dataclass
class MinedCandidate:
    """A synthesized novel feature candidate enriched with AST dependency & complexity analysis."""

    task_slug: str
    commit_sha: str
    base_commit_sha: str
    base_tag: str
    commit_date: str
    commit_summary: str
    commit_body: str
    archetype: str
    upstream_absent_verified: bool
    upstream_probe_symbols: list[str]
    src_files: list[str]
    test_files: list[str]
    lines_added: int
    lines_removed: int
    modified_symbols: list[dict[str, Any]]
    public_symbols: list[str]
    private_symbols: list[str]
    call_graph_edges: list[dict[str, Any]]
    added_test_functions: list[str]
    modified_test_functions: list[str]
    fail_to_pass_tests: list[str]
    pass_to_pass_tests: list[str]
    behavioral_requirements: list[str]
    public_api_notes: list[str]
    cyclomatic_complexity_before: int
    cyclomatic_complexity_after: int
    cyclomatic_complexity_delta: int
    cross_file_coupling_score: float
    ast_complexity_score: float
    difficulty: str
    category: str
    tags: list[str]
    # In-memory synthesis payloads (omitted from compact JSON summaries)
    unified_diff: str = field(default="", repr=False)
    test_outputs_code: str = field(default="", repr=False)
    patched_sources: dict[str, str] = field(default_factory=dict, repr=False)


def ensure_repo_cloned(repo_url: str, cache_dir: Path) -> git.Repo:
    """Clone pallets/click if missing, or open the existing local clone."""
    if (cache_dir / ".git").exists():
        return git.Repo(cache_dir)
    cache_dir.parent.mkdir(parents=True, exist_ok=True)
    return git.Repo.clone_from(repo_url, cache_dir)


def compute_cyclomatic_complexity(node: ast.AST) -> int:
    """Compute McCabe cyclomatic complexity of an AST function/method/class node."""
    complexity = 1
    for sub in ast.walk(node):
        if isinstance(
            sub,
            (
                ast.If,
                ast.For,
                ast.AsyncFor,
                ast.While,
                ast.ExceptHandler,
                ast.With,
                ast.AsyncWith,
                ast.IfExp,
                ast.Assert,
            ),
        ):
            complexity += 1
        elif isinstance(sub, ast.BoolOp):
            complexity += max(len(sub.values) - 1, 1)
        elif isinstance(sub, ast.comprehension):
            complexity += 1 + len(sub.ifs)
        elif hasattr(ast, "match_case") and isinstance(sub, ast.match_case):
            complexity += 1
    return complexity


def _format_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    """Reconstruct a clean function signature string from an AST node."""
    try:
        args_str = ast.unparse(node.args)
    except Exception:
        args_str = "..."
    ret = ""
    if node.returns is not None:
        try:
            ret = f" -> {ast.unparse(node.returns)}"
        except Exception:
            ret = ""
    return f"def {node.name}({args_str}){ret}"


def _extract_calls(node: ast.AST) -> list[str]:
    """Collect called function/method identifiers inside an AST subtree."""
    calls: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Call):
            func = sub.func
            if isinstance(func, ast.Name):
                calls.add(func.id)
            elif isinstance(func, ast.Attribute):
                calls.add(func.attr)
    return sorted(calls)


def parse_module_symbols(source: str, file_path: str) -> dict[str, SymbolNode]:
    """Parse a Python source file with `ast` and map qualified symbol names to SymbolNodes."""
    symbols: dict[str, SymbolNode] = {}
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return symbols

    module_is_private = Path(file_path).stem.startswith("_") and Path(file_path).stem != "__init__"

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            is_priv = module_is_private or node.name.startswith("_")
            symbols[node.name] = SymbolNode(
                file_path=file_path,
                qualified_name=node.name,
                kind="function",
                is_private=is_priv,
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno),
                signature=_format_signature(node),
                cyclomatic_complexity=compute_cyclomatic_complexity(node),
                docstring=ast.get_docstring(node),
                calls=_extract_calls(node),
            )
        elif isinstance(node, ast.ClassDef):
            cls_is_priv = module_is_private or node.name.startswith("_")
            symbols[node.name] = SymbolNode(
                file_path=file_path,
                qualified_name=node.name,
                kind="class",
                is_private=cls_is_priv,
                lineno=node.lineno,
                end_lineno=getattr(node, "end_lineno", node.lineno),
                signature=f"class {node.name}",
                cyclomatic_complexity=compute_cyclomatic_complexity(node),
                docstring=ast.get_docstring(node),
                calls=[],
            )
            for item in node.body:
                if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    qname = f"{node.name}.{item.name}"
                    meth_is_priv = cls_is_priv or (
                        item.name.startswith("_")
                        and not (item.name.startswith("__") and item.name.endswith("__"))
                    )
                    symbols[qname] = SymbolNode(
                        file_path=file_path,
                        qualified_name=qname,
                        kind="method",
                        is_private=meth_is_priv,
                        lineno=item.lineno,
                        end_lineno=getattr(item, "end_lineno", item.lineno),
                        signature=_format_signature(item),
                        cyclomatic_complexity=compute_cyclomatic_complexity(item),
                        docstring=ast.get_docstring(item),
                        calls=_extract_calls(item),
                    )
    return symbols


def _read_blob_text(commit: git.Commit, path: str) -> str:
    """Read UTF-8 text of a file at a given commit, returning '' if absent."""
    try:
        blob = commit.tree / path
        return blob.data_stream.read().decode("utf-8", errors="replace")
    except KeyError:
        return ""


def _symbol_body_fingerprint(source: str, sym: SymbolNode) -> str:
    """Return normalized AST dump of a symbol's definition for semantic diff detection."""
    lines = source.splitlines()
    snippet = "\n".join(lines[sym.lineno - 1 : sym.end_lineno])
    try:
        parsed = ast.parse(textwrap.dedent(snippet))
        return ast.dump(parsed, include_attributes=False)
    except SyntaxError:
        return snippet.strip()


def _extract_module_private_constants(source: str) -> set[str]:
    """Find top-level private module constants/variables."""
    priv: set[str] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return priv
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id.startswith("_"):
                    priv.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if node.target.id.startswith("_"):
                priv.add(node.target.id)
    return priv


def _parse_base_click_symbols(base_commit: git.Commit) -> dict[str, dict[str, SymbolNode]]:
    """Parse all src/click/*.py modules at the pinned 8.5.1 commit once for fast reuse."""
    cached: dict[str, dict[str, SymbolNode]] = {}
    try:
        click_tree = base_commit.tree / "src" / "click"
        for blob in click_tree.traverse():
            if getattr(blob, "type", None) == "blob" and blob.path.endswith(".py"):
                src = blob.data_stream.read().decode("utf-8", errors="replace")
                cached[blob.path] = parse_module_symbols(src, blob.path)
    except KeyError:
        pass
    return cached


def _diff_ast_symbols_from_sources(
    base_commit: git.Commit,
    src_files: list[str],
    patched_sources: dict[str, str],
    base_symbol_cache: dict[str, dict[str, SymbolNode]] | None = None,
) -> tuple[list[SymbolNode], set[str], list[dict[str, Any]], int, int, float]:
    """Compare ASTs between pinned 8.5.1 baseline and synthesized feature sources."""
    modified: list[SymbolNode] = []
    private_symbols: set[str] = set()
    all_after_symbols: dict[str, SymbolNode] = {}
    all_after_by_short: dict[str, list[str]] = {}
    cc_before_total = 0
    cc_after_total = 0

    if base_symbol_cache is None:
        base_symbol_cache = _parse_base_click_symbols(base_commit)

    for bpath, syms in base_symbol_cache.items():
        use_syms = parse_module_symbols(patched_sources[bpath], bpath) if bpath in patched_sources else syms
        for qn, sym in use_syms.items():
            key = f"{bpath}::{qn}"
            all_after_symbols[key] = sym
            short = qn.split(".")[-1]
            all_after_by_short.setdefault(short, []).append(key)

    for path in src_files:
        before_src = _read_blob_text(base_commit, path)
        after_src = patched_sources.get(path, before_src)

        before_syms = base_symbol_cache.get(path) or parse_module_symbols(before_src, path)
        after_syms = parse_module_symbols(after_src, path)

        stem = Path(path).stem
        if stem.startswith("_") and stem != "__init__":
            private_symbols.add(stem)

        before_consts = _extract_module_private_constants(before_src)
        after_consts = _extract_module_private_constants(after_src)
        private_symbols.update(after_consts - before_consts)
        private_symbols.update(before_consts - after_consts)

        for qname, sym in after_syms.items():
            if qname not in before_syms:
                modified.append(sym)
                if sym.kind in ("function", "method"):
                    cc_after_total += sym.cyclomatic_complexity
                if sym.is_private:
                    private_symbols.add(qname.split(".")[-1])
            else:
                if _symbol_body_fingerprint(before_src, before_syms[qname]) != _symbol_body_fingerprint(
                    after_src, sym
                ):
                    modified.append(sym)
                    if sym.kind in ("function", "method"):
                        cc_before_total += before_syms[qname].cyclomatic_complexity
                        cc_after_total += sym.cyclomatic_complexity
                    if sym.is_private:
                        private_symbols.add(qname.split(".")[-1])

        for qname, sym in before_syms.items():
            if qname not in after_syms:
                if sym.kind in ("function", "method"):
                    cc_before_total += sym.cyclomatic_complexity
                if sym.is_private:
                    private_symbols.add(qname.split(".")[-1])

    # Build call-graph edges involving modified functions/methods
    edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str]] = set()
    modified_keys = {f"{s.file_path}::{s.qualified_name}" for s in modified}
    modified_short_names = {
        s.qualified_name.split(".")[-1]: f"{s.file_path}::{s.qualified_name}"
        for s in modified
        if s.qualified_name.split(".")[-1] != "__init__"
    }

    for sym in modified:
        src_key = f"{sym.file_path}::{sym.qualified_name}"
        for callee in sym.calls:
            if callee in all_after_by_short:
                for target_key in all_after_by_short[callee]:
                    if target_key != src_key and (src_key, target_key) not in seen_edges:
                        seen_edges.add((src_key, target_key))
                        target_file = target_key.split("::", 1)[0]
                        edges.append(
                            {
                                "caller": src_key,
                                "callee": target_key,
                                "direction": "outgoing",
                                "cross_file": target_file != sym.file_path,
                            }
                        )

    for key, sym in all_after_symbols.items():
        if key in modified_keys:
            continue
        for callee in sym.calls:
            if callee in modified_short_names:
                target_key = modified_short_names[callee]
                if (key, target_key) not in seen_edges:
                    seen_edges.add((key, target_key))
                    target_file = target_key.split("::", 1)[0]
                    edges.append(
                        {
                            "caller": key,
                            "callee": target_key,
                            "direction": "incoming",
                            "cross_file": target_file != sym.file_path,
                        }
                    )

    cross_file_edges = sum(1 for e in edges if e["cross_file"])
    intra_file_edges = len(edges) - cross_file_edges
    coupling_score = round(
        (len(src_files) - 1) * 3.5 + min(cross_file_edges, 15) * 0.9 + min(intra_file_edges, 15) * 0.25,
        2,
    )

    return modified, private_symbols, edges[:40], cc_before_total, cc_after_total, coupling_score


def _calibrate_difficulty_and_tags(
    src_files: list[str],
    num_modified_funcs: int,
    cc_delta: int,
    coupling_score: float,
    lines_changed: int,
    archetype: str,
) -> tuple[str, str, list[str]]:
    """Calibrate difficulty (`easy`, `medium`, `hard`) from ΔCC, AST coupling, and multi-file scope."""
    category = "feature-development"

    cal_index = (
        abs(cc_delta) * 1.15
        + coupling_score * 0.40
        + num_modified_funcs * 1.1
        + (4.5 if len(src_files) >= 2 else 0.0)
        + (3.0 if lines_changed >= 75 else 0.0)
    )
    if cal_index >= 33.0:
        difficulty = "hard"
    elif cal_index >= 21.0:
        difficulty = "medium"
    else:
        difficulty = "easy"

    tags = ["python", "cli", "pallets-click", archetype, category]
    for path in src_files:
        stem = Path(path).stem.lstrip("_")
        if stem and stem != "init" and stem not in tags:
            tags.append(stem)
    return difficulty, category, tags


def _feature_to_candidate(
    base_commit: git.Commit,
    base_tag: str,
    feat: SynthesizedFeature,
    base_symbol_cache: dict[str, dict[str, SymbolNode]] | None = None,
) -> MinedCandidate:
    """Enrich a SynthesizedFeature with real AST diffs, McCabe ΔCC, and call-graph coupling."""
    lines_added = sum(
        1 for line in feat.unified_diff.splitlines() if line.startswith("+") and not line.startswith("+++")
    )
    lines_removed = sum(
        1 for line in feat.unified_diff.splitlines() if line.startswith("-") and not line.startswith("---")
    )
    total_changed = lines_added + lines_removed

    (
        modified_syms,
        private_syms,
        call_edges,
        cc_before,
        cc_after,
        coupling_score,
    ) = _diff_ast_symbols_from_sources(
        base_commit,
        feat.target_files,
        feat.patched_sources,
        base_symbol_cache=base_symbol_cache,
    )

    cc_delta = cc_after - cc_before
    func_like = [s for s in modified_syms if s.kind in ("function", "method")]
    public_syms = sorted({s.qualified_name for s in modified_syms if not s.is_private})

    multi_file_score = min(len(feat.target_files), 4) * 3.0
    multi_func_score = min(len(func_like), 8) * 1.8
    call_graph_score = min(len(call_edges), 20) * 0.45
    cc_score = min(abs(cc_delta), 16) * 0.65
    test_signal_score = min(len(feat.fail_to_pass_tests) * 1.5 + len(feat.pass_to_pass_tests) * 0.15, 8.5)
    size_bonus = 2.0 if 20 <= total_changed <= 160 else 0.5
    core_modules = {"core", "parser", "formatting", "exceptions", "decorators", "testing", "types"}
    module_stems = {Path(f).stem.lstrip("_") for f in feat.target_files}
    core_bonus = 2.0 if (module_stems & core_modules) else 0.0

    ast_score = round(
        multi_file_score
        + multi_func_score
        + call_graph_score
        + cc_score
        + test_signal_score
        + size_bonus
        + core_bonus,
        2,
    )

    difficulty, category, tags = _calibrate_difficulty_and_tags(
        src_files=feat.target_files,
        num_modified_funcs=len(func_like),
        cc_delta=cc_delta,
        coupling_score=coupling_score,
        lines_changed=total_changed,
        archetype=feat.archetype,
    )

    return MinedCandidate(
        task_slug=feat.task_slug,
        commit_sha=f"novel-{base_tag}-{feat.task_slug}",
        base_commit_sha=base_commit.hexsha,
        base_tag=base_tag,
        commit_date=base_commit.committed_datetime.date().isoformat(),
        commit_summary=feat.title,
        commit_body=feat.summary,
        archetype=feat.archetype,
        upstream_absent_verified=feat.upstream_absent_verified,
        upstream_probe_symbols=feat.upstream_probe_symbols,
        src_files=feat.target_files,
        test_files=feat.regression_test_files,
        lines_added=lines_added,
        lines_removed=lines_removed,
        modified_symbols=[asdict(s) for s in modified_syms],
        public_symbols=public_syms,
        private_symbols=sorted(private_syms),
        call_graph_edges=call_edges,
        added_test_functions=feat.fail_to_pass_tests,
        modified_test_functions=[],
        fail_to_pass_tests=feat.fail_to_pass_tests,
        pass_to_pass_tests=feat.pass_to_pass_tests,
        behavioral_requirements=feat.behavioral_requirements,
        public_api_notes=feat.public_api_notes,
        cyclomatic_complexity_before=cc_before,
        cyclomatic_complexity_after=cc_after,
        cyclomatic_complexity_delta=cc_delta,
        cross_file_coupling_score=coupling_score,
        ast_complexity_score=ast_score,
        difficulty=difficulty,
        category=category,
        tags=tags,
        unified_diff=feat.unified_diff,
        test_outputs_code=feat.test_outputs_code,
        patched_sources=feat.patched_sources,
    )


def mine_candidates(config: PipelineConfig) -> list[MinedCandidate]:
    """Run Stage 1: synthesize novel non-upstream Click 8.5.1 features & analyze AST complexity."""
    repo = ensure_repo_cloned(config.repo_url, config.repo_cache_dir)
    base_commit = repo.commit(config.base_commit_sha)
    base_symbol_cache = _parse_base_click_symbols(base_commit)
    features = synthesize_novel_features(repo, base_commit.hexsha, num_tasks=8)
    candidates = [
        _feature_to_candidate(base_commit, config.base_tag, feat, base_symbol_cache=base_symbol_cache)
        for feat in features
    ]
    return candidates


def select_diverse_top_candidates(
    candidates: list[MinedCandidate],
    num_tasks: int,
    pinned_slugs: list[str] | None = None,
) -> list[MinedCandidate]:
    """Select top-N novel feature candidates balanced across all 4 archetypes."""
    if pinned_slugs:
        selected: list[MinedCandidate] = []
        for prefix in pinned_slugs:
            for c in candidates:
                if (c.task_slug.startswith(prefix) or c.commit_sha.startswith(prefix)) and c not in selected:
                    selected.append(c)
                    break
        return selected[:num_tasks]

    selected = []
    used: set[str] = set()
    by_archetype: dict[str, list[MinedCandidate]] = {arch: [] for arch in ARCHETYPES}
    for c in candidates:
        by_archetype.setdefault(c.archetype, []).append(c)

    per_arch_quota = max(1, (num_tasks + len(ARCHETYPES) - 1) // len(ARCHETYPES))
    for _ in range(per_arch_quota):
        for arch in ARCHETYPES:
            if len(selected) >= num_tasks:
                break
            pool = [c for c in by_archetype.get(arch, []) if c.task_slug not in used]
            if not pool:
                continue
            chosen = pool[0]
            selected.append(chosen)
            used.add(chosen.task_slug)

    for c in candidates:
        if len(selected) >= num_tasks:
            break
        if c.task_slug not in used:
            selected.append(c)
            used.add(c.task_slug)

    return selected


def export_ast_call_graphs(candidates: list[MinedCandidate], output_dir: Path) -> None:
    """Export per-task AST dependency graph JSON files for visualization & analysis."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for cand in candidates:
        nodes_map: dict[str, dict[str, Any]] = {}
        for sym in cand.modified_symbols:
            node_id = f"{sym['file_path']}::{sym['qualified_name']}"
            nodes_map[node_id] = {
                "id": node_id,
                "label": sym["qualified_name"],
                "file": sym["file_path"],
                "kind": sym["kind"],
                "is_private": sym["is_private"],
                "cyclomatic_complexity": sym.get("cyclomatic_complexity", 1),
                "modified": True,
            }
        edges_out: list[dict[str, Any]] = []
        for edge in cand.call_graph_edges:
            for endpoint in (edge["caller"], edge["callee"]):
                if endpoint not in nodes_map:
                    fpath, qname = endpoint.split("::", 1) if "::" in endpoint else ("src/click/core.py", endpoint)
                    nodes_map[endpoint] = {
                        "id": endpoint,
                        "label": qname,
                        "file": fpath,
                        "kind": "method" if "." in qname else "function",
                        "is_private": qname.split(".")[-1].startswith("_") or Path(fpath).stem.startswith("_"),
                        "cyclomatic_complexity": 1,
                        "modified": False,
                    }
            edges_out.append(
                {
                    "source": edge["caller"],
                    "target": edge["callee"],
                    "direction": edge["direction"],
                    "cross_file": edge.get("cross_file", False),
                }
            )
        graph_payload = {
            "task_slug": cand.task_slug,
            "archetype": cand.archetype,
            "difficulty": cand.difficulty,
            "base_tag": cand.base_tag,
            "base_commit": cand.base_commit_sha,
            "upstream_absent_verified": cand.upstream_absent_verified,
            "cyclomatic_complexity_before": cand.cyclomatic_complexity_before,
            "cyclomatic_complexity_after": cand.cyclomatic_complexity_after,
            "cyclomatic_complexity_delta": cand.cyclomatic_complexity_delta,
            "cross_file_coupling_score": cand.cross_file_coupling_score,
            "nodes": list(nodes_map.values()),
            "edges": edges_out,
        }
        (output_dir / f"{cand.task_slug}.json").write_text(
            json.dumps(graph_payload, indent=2), encoding="utf-8"
        )


def save_mined_candidates(candidates: list[MinedCandidate], output_path: Path) -> None:
    """Persist Stage 1 synthesized & AST-analyzed candidate metadata to JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    archetype_counts = {arch: 0 for arch in ARCHETYPES}
    difficulty_counts = {"easy": 0, "medium": 0, "hard": 0}
    serialized: list[dict[str, Any]] = []
    for c in candidates:
        archetype_counts[c.archetype] = archetype_counts.get(c.archetype, 0) + 1
        difficulty_counts[c.difficulty] = difficulty_counts.get(c.difficulty, 0) + 1
        item = asdict(c)
        # Keep mined_candidates.json compact (raw patches/tests live inside tasks/<slug>/)
        item.pop("unified_diff", None)
        item.pop("test_outputs_code", None)
        item.pop("patched_sources", None)
        serialized.append(item)
    payload = {
        "base_tag": candidates[0].base_tag if candidates else "",
        "base_commit_sha": candidates[0].base_commit_sha if candidates else "",
        "total_candidates": len(candidates),
        "all_upstream_absent_verified": all(c.upstream_absent_verified for c in candidates),
        "archetype_distribution": archetype_counts,
        "difficulty_distribution": difficulty_counts,
        "candidates": serialized,
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
