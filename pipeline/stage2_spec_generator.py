"""Stage 2: Anti-Leakage Spec Generator, AST Symbol Scrubber & Spec Completeness Scorer.

Synthesizes clear, unambiguous Harbor `instruction.md` task specifications
for novel `pallets/click@8.5.1` features describing strictly public CLI / API
contracts while:
  1. Scrubbing & auditing 6 leakage vectors (private AST symbols, private module
     paths, commit SHAs, PR/issue refs, line numbers, hidden test names/asserts).
  2. Scoring Specification Completeness & Ambiguity (0-100) across 5 deterministic
     rubric dimensions against the public contracts exercised in `test_outputs.py`.
"""

from __future__ import annotations

import ast
import json
import os
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import git

from pipeline.stage1_miner import MinedCandidate, _read_blob_text, parse_module_symbols

# Patterns that must never appear in a zero-leakage instruction.md
_PR_OR_ISSUE_RE = re.compile(r"(?:#\d{2,6}\b|https?://github\.com/pallets/click/\S+)")
_LINE_NUM_RE = re.compile(r"(?:\bline\s+\d+\b|\.py:\d+\b|@@\s*-\d+)", re.IGNORECASE)
_DIFF_MARKER_RE = re.compile(r"(?:^diff --git\b|^---\s+a/|^\+\+\+\s+b/)", re.MULTILINE)
_RST_DIRECTIVE_RE = re.compile(
    r"\.\.\s+(?:versionchanged|versionadded|deprecated|note|seealso)::.*?(?=\n\S|\Z)",
    re.DOTALL,
)
_PRIVATE_MODULE_RE = re.compile(r"\b(?:src/click/|click\.)(?!__init__\b)_[a-zA-Z0-9_]+\b")
_UNRESOLVED_MARKUP_RE = re.compile(r"(?::(?:class|func|meth|attr|exc|ref):`|\{(?:class|func|meth|ref)\}`)")
_VAGUE_PHRASE_RE = re.compile(r"\b(?:TBD|TODO|FIXME|somehow|maybe|etc\.)\b", re.IGNORECASE)


@dataclass
class LeakageFinding:
    """Single detected leakage violation."""

    category: str
    token: str
    detail: str


@dataclass
class SpecQualityScore:
    """Deterministic Specification Completeness & Ambiguity Score (0-100)."""

    completeness_score: float
    grade: str
    dimension_scores: dict[str, float]
    covered_public_symbols: list[str] = field(default_factory=list)
    missing_public_contracts: list[str] = field(default_factory=list)
    ambiguity_flags: list[str] = field(default_factory=list)


@dataclass
class LeakageAuditResult:
    """Structured result of the Stage 2 AST anti-leakage + spec quality audit."""

    task_slug: str
    passed: bool
    total_leaks: int
    spec_completeness_score: float = 0.0
    spec_quality: dict[str, Any] = field(default_factory=dict)
    scrubbed_tokens: list[str] = field(default_factory=list)
    checked_private_symbols: list[str] = field(default_factory=list)
    checked_test_functions: list[str] = field(default_factory=list)
    findings: list[dict[str, str]] = field(default_factory=list)


def _clean_rst_docstring(doc: str | None) -> str:
    """Convert Sphinx/RST and MyST docstring prose into clean Markdown without version/PR directives."""
    if not doc:
        return ""
    text = _RST_DIRECTIVE_RE.sub("", doc)
    text = _PR_OR_ISSUE_RE.sub("", text)
    text = re.sub(r":[a-z]+:`~?(?:[a-zA-Z0-9_.]+\.)?([a-zA-Z0-9_]+)`", r"`\1`", text)
    text = re.sub(r"\{ref\}`([^`<]+?)\s*<[^>]+>`", r"\1", text)
    text = re.sub(r"\{[a-z]+\}`~?([^`]+)`", r"`\1`", text)
    text = re.sub(r"``([^`]+)``", r"`\1`", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _extract_test_leak_inventory(test_code: str) -> tuple[list[str], list[str]]:
    """Parse test_outputs.py with Python AST to extract test function names and assert lines."""
    test_names: list[str] = []
    assert_snippets: list[str] = []
    if not test_code.strip():
        return test_names, assert_snippets
    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return test_names, assert_snippets

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            test_names.append(node.name)
        elif isinstance(node, ast.Assert):
            try:
                snippet = ast.unparse(node).strip()
                if len(snippet) >= 18:
                    assert_snippets.append(snippet)
            except Exception:
                pass
    return sorted(set(test_names)), sorted(set(assert_snippets))


def _extract_test_public_contracts(test_code: str) -> set[str]:
    """Extract public click.* attributes and public exception names referenced in test_outputs.py."""
    contracts: set[str] = set()
    if not test_code.strip():
        return contracts
    try:
        tree = ast.parse(test_code)
    except SyntaxError:
        return contracts

    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if node.name.startswith("test_regression_") or node.name == "runner":
                continue
            for sub in ast.walk(node):
                if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Name) and sub.value.id == "click":
                    if not sub.attr.startswith("_") and sub.attr not in {
                        "command",
                        "option",
                        "argument",
                        "echo",
                        "group",
                        "style",
                        "secho",
                    }:
                        contracts.add(sub.attr)
    return contracts


def _collect_public_api_contract(
    repo: git.Repo, candidate: MinedCandidate
) -> list[dict[str, str]]:
    """Extract scrubbed public signatures and docstring summaries from AST (zero private symbols)."""
    base_commit = repo.commit(candidate.base_commit_sha)

    contracts: list[dict[str, str]] = []
    seen: set[str] = set()

    for path in candidate.src_files:
        stem = Path(path).stem
        if stem.startswith("_") and stem != "__init__":
            continue
        before_src = _read_blob_text(base_commit, path)
        after_src = candidate.patched_sources.get(path, before_src)
        before_syms = parse_module_symbols(before_src, path)
        after_syms = parse_module_symbols(after_src, path)

        for sym_dict in candidate.modified_symbols:
            if sym_dict["file_path"] != path or sym_dict["is_private"]:
                continue
            qname = sym_dict["qualified_name"]
            if qname in seen or qname not in after_syms:
                continue
            seen.add(qname)

            after_sym = after_syms[qname]
            before_sym = before_syms.get(qname)
            status = "new" if before_sym is None else "updated"

            doc_clean = _clean_rst_docstring(after_sym.docstring)
            paragraphs = [
                p.strip()
                for p in doc_clean.split("\n\n")
                if p.strip() and not p.strip().startswith(":param")
            ]
            limit = 1 if after_sym.kind == "class" else 2
            doc_summary = "\n\n".join(paragraphs[:limit]) if paragraphs else ""

            contracts.append(
                {
                    "module": f"click.{stem}" if stem != "__init__" else "click",
                    "symbol": qname,
                    "kind": after_sym.kind,
                    "status": status,
                    "signature": after_sym.signature,
                    "doc": doc_summary,
                }
            )
    return contracts


def _extract_new_top_level_exports(repo: git.Repo, candidate: MinedCandidate) -> list[str]:
    """Detect newly exported public symbols in src/click/__init__.py."""
    if "src/click/__init__.py" not in candidate.src_files:
        return []
    base_commit = repo.commit(candidate.base_commit_sha)
    before_init = _read_blob_text(base_commit, "src/click/__init__.py")
    after_init = candidate.patched_sources.get("src/click/__init__.py", before_init)
    before_exports = set(re.findall(r"from\s+\.\w+\s+import\s+(\w+)\s+as\s+(\w+)", before_init))
    after_exports = set(re.findall(r"from\s+\.\w+\s+import\s+(\w+)\s+as\s+(\w+)", after_init))
    return sorted({alias for _, alias in (after_exports - before_exports) if not alias.startswith("_")})


def _scrub_spec_text(
    text: str,
    candidate: MinedCandidate,
    test_names: list[str],
) -> tuple[str, list[str]]:
    """Apply AST Symbol Scrubbing & metadata stripping to guarantee zero leakage."""
    scrubbed: list[str] = []
    result = text

    for m in _PR_OR_ISSUE_RE.findall(result):
        scrubbed.append(m)
    result = _PR_OR_ISSUE_RE.sub("", result)

    for sha in (candidate.commit_sha, candidate.base_commit_sha):
        for length in (40, 12, 10, 8, 7):
            if len(sha) >= length:
                prefix = sha[:length]
                if prefix in result:
                    scrubbed.append(prefix)
                    result = result.replace(prefix, "[redacted-commit]")

    for priv in sorted(candidate.private_symbols, key=len, reverse=True):
        if len(priv) < 3:
            continue
        pat = re.compile(rf"`?\b{re.escape(priv)}\b`?")
        if pat.search(result):
            scrubbed.append(priv)
            result = pat.sub("internal helper", result)

    for m in _PRIVATE_MODULE_RE.findall(result):
        scrubbed.append(m)
    result = _PRIVATE_MODULE_RE.sub("internal module", result)

    for m in _LINE_NUM_RE.findall(result):
        scrubbed.append(m)
    result = _LINE_NUM_RE.sub("", result)
    result = _DIFF_MARKER_RE.sub("", result)

    for tname in sorted(test_names, key=len, reverse=True):
        pat = re.compile(rf"`?\b{re.escape(tname)}\b`?")
        if pat.search(result):
            scrubbed.append(tname)
            result = pat.sub("verification test", result)

    result = re.sub(r"[ \t]+\n", "\n", result)
    result = re.sub(r"\(\s*\)", "", result)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip() + "\n", sorted(set(scrubbed))


def score_spec_completeness(
    instruction_text: str,
    candidate: MinedCandidate,
    test_outputs_code: str,
) -> SpecQualityScore:
    """Deterministically score `instruction.md` completeness & ambiguity (0-100)."""
    ambiguity_flags: list[str] = []
    missing_contracts: list[str] = []

    # 1. Public API Symbol & Signature Coverage (30 pts)
    pub_syms = candidate.public_symbols
    covered_syms: list[str] = []
    if pub_syms:
        for sym in pub_syms:
            short = sym.split(".")[-1]
            if sym in instruction_text or (short != "__init__" and short in instruction_text):
                covered_syms.append(sym)
            else:
                missing_contracts.append(f"public symbol `{sym}`")
        sig_score = 30.0 * (len(covered_syms) / len(pub_syms))
    else:
        sig_score = 30.0

    # 2. Parameter & Type Signature Coverage (20 pts)
    has_code_sig = bool(re.search(r"```python\n(?:def |class )", instruction_text))
    param_score = 20.0 if has_code_sig else 10.0
    if not has_code_sig:
        ambiguity_flags.append("Missing typed Python signature block in Public API Surface.")

    # 3. Verifier Public Contract Alignment (20 pts)
    test_contracts = _extract_test_public_contracts(test_outputs_code)
    if test_contracts:
        matched = [c for c in test_contracts if c in instruction_text]
        unmatched = sorted(test_contracts - set(matched))
        modified_text = " ".join(candidate.public_symbols)
        relevant_missing = [u for u in unmatched if u in modified_text]
        for u in relevant_missing:
            missing_contracts.append(f"tested contract `{u}`")
        if relevant_missing:
            contract_score = max(0.0, 20.0 * (1.0 - len(relevant_missing) / max(len(test_contracts), 1)))
        else:
            contract_score = 20.0
    else:
        contract_score = 20.0

    # 4. Workspace, Scope & Acceptance Clarity (15 pts)
    clarity_checks = [
        "/app" in instruction_text,
        "## Behavioral Requirements" in instruction_text,
        "## Scope & Constraints" in instruction_text,
        "## Acceptance Criteria" in instruction_text,
        "pytest" in instruction_text,
    ]
    clarity_score = 15.0 * (sum(clarity_checks) / len(clarity_checks))

    # 5. Ambiguity-Free Prose Quality (15 pts)
    ambiguity_score = 15.0
    if _UNRESOLVED_MARKUP_RE.search(instruction_text):
        ambiguity_score -= 5.0
        ambiguity_flags.append("Unresolved Sphinx/MyST markup detected in specification.")
    if _VAGUE_PHRASE_RE.search(instruction_text):
        ambiguity_score -= 5.0
        ambiguity_flags.append("Vague or placeholder wording (e.g., TBD/etc.) detected.")
    word_count = len(instruction_text.split())
    if word_count < 85:
        ambiguity_score -= 5.0
        ambiguity_flags.append(f"Specification is terse ({word_count} words); may be underspecified.")
    ambiguity_score = max(0.0, ambiguity_score)

    total = round(sig_score + param_score + contract_score + clarity_score + ambiguity_score, 1)
    if total >= 90.0:
        grade = "A"
    elif total >= 80.0:
        grade = "B"
    elif total >= 70.0:
        grade = "C"
    else:
        grade = "D"

    return SpecQualityScore(
        completeness_score=total,
        grade=grade,
        dimension_scores={
            "public_api_signature_coverage": round(sig_score, 1),
            "parameter_type_coverage": round(param_score, 1),
            "test_contract_alignment": round(contract_score, 1),
            "workspace_and_acceptance_clarity": round(clarity_score, 1),
            "ambiguity_free_prose": round(ambiguity_score, 1),
        },
        covered_public_symbols=covered_syms,
        missing_public_contracts=missing_contracts,
        ambiguity_flags=ambiguity_flags,
    )


def _maybe_polish_with_llm(draft_spec: str, model_name: str | None) -> str:
    """Optional LLM refinement hook when an API key & model are configured."""
    if not model_name:
        return draft_spec
    if not (os.getenv("OPENAI_API_KEY") or os.getenv("ANTHROPIC_API_KEY") or os.getenv("GEMINI_API_KEY")):
        return draft_spec
    try:
        import litellm

        resp = litellm.completion(
            model=model_name,
            temperature=0.0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You refine software engineering feature specifications for Harbor benchmarks. "
                        "Keep the exact public API contract, file workspace path (/app), and behavioral "
                        "requirements. NEVER invent or include internal private helper names starting with '_', "
                        "line numbers, commit hashes, PR numbers, or unit test names."
                    ),
                },
                {"role": "user", "content": draft_spec},
            ],
        )
        content = resp.choices[0].message.content
        return content.strip() + "\n" if content else draft_spec
    except Exception:
        return draft_spec


def generate_instruction(
    repo: git.Repo,
    candidate: MinedCandidate,
    test_outputs_code: str = "",
    llm_model: str | None = None,
) -> tuple[str, LeakageAuditResult]:
    """Generate, scrub, anti-leakage audit, and completeness-score `instruction.md`."""
    contracts = _collect_public_api_contract(repo, candidate)
    new_exports = _extract_new_top_level_exports(repo, candidate)
    test_names, _ = _extract_test_leak_inventory(test_outputs_code)

    clean_title = _PR_OR_ISSUE_RE.sub("", candidate.commit_summary).strip().rstrip(".")
    public_modules = sorted(
        {
            f"`/app/{f}`"
            for f in candidate.src_files
            if not Path(f).stem.startswith("_") or Path(f).stem == "__init__"
        }
    )
    if not public_modules:
        public_modules = ["`/app/src/click/`"]

    lines: list[str] = [
        f"# Feature Request: {clean_title}",
        "",
        "## Overview",
        "",
        (
            "You are developing a new feature in the `pallets/click` Python CLI framework checked out at `/app` "
            "(installed in editable mode in the active Python environment). "
            f"Implement this feature cleanly (archetype: `{candidate.archetype}`) while preserving full "
            "backward compatibility with existing Click APIs, help formatting, and `to_info_dict()` defaults."
        ),
        "",
        "## Problem Statement",
        "",
        candidate.commit_body.strip(),
        "",
    ]

    requirements = list(candidate.behavioral_requirements)
    if new_exports:
        exports_fmt = ", ".join(f"`click.{name}`" for name in new_exports)
        req_export = f"Export {exports_fmt} from the top-level `click` package (`/app/src/click/__init__.py`)."
        if req_export not in requirements:
            requirements.append(req_export)

    if requirements:
        lines.extend(["## Behavioral Requirements", ""])
        for req in requirements:
            lines.append(f"- {req}")
        lines.append("")

    if candidate.public_api_notes:
        lines.extend(["## Public API Contracts & Output Details", ""])
        for note in candidate.public_api_notes:
            lines.append(f"- {note}")
        lines.append("")

    if contracts:
        lines.extend(["## Public API Surface", ""])
        for c in contracts:
            lines.append(f"### `{c['module']}.{c['symbol']}` ({c['status']} {c['kind']})")
            lines.append("")
            lines.append("```python")
            lines.append(c["signature"])
            lines.append("```")
            if c["doc"]:
                lines.append("")
                lines.append(c["doc"])
            lines.append("")

    lines.extend(
        [
            "## Scope & Constraints",
            "",
            f"- Primary public module(s) involved: {', '.join(public_modules)} (you may update supporting modules under `/app/src/click/` as needed).",
            "- Do not add new third-party runtime dependencies; use only Python's standard library and existing Click modules.",
            "- Preserve default `to_info_dict()` output when the new feature option/parameter is not explicitly configured.",
            "- Verify your implementation locally with `pytest` from `/app` before finishing.",
            "",
            "## Acceptance Criteria",
            "",
            "- All public API signatures, validation rules, error messages, help/JSON outputs, and edge cases described above work deterministically.",
            "- All existing `click` regression tests continue to pass without warnings.",
            "",
        ]
    )

    draft = "\n".join(lines)
    draft = _maybe_polish_with_llm(draft, llm_model)
    final_spec, scrubbed_tokens = _scrub_spec_text(draft, candidate, test_names)

    audit = audit_instruction_leakage(
        instruction_text=final_spec,
        candidate=candidate,
        test_outputs_code=test_outputs_code,
        scrubbed_tokens=scrubbed_tokens,
    )
    return final_spec, audit


def audit_instruction_leakage(
    instruction_text: str,
    candidate: MinedCandidate,
    test_outputs_code: str = "",
    scrubbed_tokens: list[str] | None = None,
) -> LeakageAuditResult:
    """Strictly audit `instruction.md` across 6 anti-leakage categories + completeness rubric."""
    findings: list[LeakageFinding] = []
    test_names, assert_snippets = _extract_test_leak_inventory(test_outputs_code)

    for priv in candidate.private_symbols:
        if len(priv) < 3:
            continue
        if re.search(rf"\b{re.escape(priv)}\b", instruction_text):
            findings.append(
                LeakageFinding(
                    category="private_ast_symbol",
                    token=priv,
                    detail="Internal private symbol from oracle diff leaked into instruction.md",
                )
            )

    for m in _PRIVATE_MODULE_RE.findall(instruction_text):
        findings.append(
            LeakageFinding(
                category="private_module_path",
                token=m,
                detail="Internal private module path leaked into instruction.md",
            )
        )

    for sha in (candidate.commit_sha, candidate.base_commit_sha):
        if len(sha) >= 7:
            short = sha[:7]
            if short in instruction_text:
                findings.append(
                    LeakageFinding(
                        category="git_commit_sha",
                        token=short,
                        detail="Git commit SHA leaked into instruction.md",
                    )
                )
    for m in _PR_OR_ISSUE_RE.findall(instruction_text):
        findings.append(
            LeakageFinding(
                category="pr_or_issue_ref",
                token=m,
                detail="GitHub PR or issue reference leaked into instruction.md",
            )
        )

    for m in _LINE_NUM_RE.findall(instruction_text):
        findings.append(
            LeakageFinding(
                category="line_number_leak",
                token=m,
                detail="Source line number or diff hunk header leaked into instruction.md",
            )
        )
    for m in _DIFF_MARKER_RE.findall(instruction_text):
        findings.append(
            LeakageFinding(
                category="diff_marker_leak",
                token=m,
                detail="Raw git diff header leaked into instruction.md",
            )
        )

    for tname in test_names:
        if re.search(rf"\b{re.escape(tname)}\b", instruction_text):
            findings.append(
                LeakageFinding(
                    category="test_function_name",
                    token=tname,
                    detail="Hidden verifier test function name leaked into instruction.md",
                )
            )

    for snippet in assert_snippets:
        if snippet in instruction_text:
            findings.append(
                LeakageFinding(
                    category="test_assertion_snippet",
                    token=snippet[:60],
                    detail="Hidden verifier assertion statement leaked into instruction.md",
                )
            )

    quality = score_spec_completeness(instruction_text, candidate, test_outputs_code)

    return LeakageAuditResult(
        task_slug=candidate.task_slug,
        passed=(len(findings) == 0),
        total_leaks=len(findings),
        spec_completeness_score=quality.completeness_score,
        spec_quality=asdict(quality),
        scrubbed_tokens=scrubbed_tokens or [],
        checked_private_symbols=candidate.private_symbols,
        checked_test_functions=test_names,
        findings=[asdict(f) for f in findings],
    )


def save_leakage_audit_report(audits: list[LeakageAuditResult], output_path: Path) -> None:
    """Write aggregated anti-leakage & spec completeness audit report JSON."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    mean_score = (
        round(sum(a.spec_completeness_score for a in audits) / len(audits), 1)
        if audits
        else 0.0
    )
    payload: dict[str, Any] = {
        "all_passed": all(a.passed for a in audits),
        "tasks_audited": len(audits),
        "total_leaks_detected": sum(a.total_leaks for a in audits),
        "total_tokens_scrubbed": sum(len(a.scrubbed_tokens) for a in audits),
        "mean_spec_completeness_score": mean_score,
        "audits": [asdict(a) for a in audits],
    }
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
