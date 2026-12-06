#!/usr/bin/env python3
"""Click Harbor Task Factory — 4-Stage Automated Pipeline Orchestrator.

Usage:
    python generate.py --num-tasks 8
    python generate.py --num-tasks 8 --no-verify
    python generate.py --verify-only
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from pipeline.config import DEFAULT_EVAL_MODELS, PipelineConfig
from pipeline.diversity_repeatability import compute_diversity_and_repeatability
from pipeline.dynamic_synthesizer import generate_zod_proof
from pipeline.stage1_miner import (
    MinedCandidate,
    ensure_repo_cloned,
    export_ast_call_graphs,
    mine_candidates,
    save_mined_candidates,
    select_diverse_top_candidates,
)
from pipeline.stage2_spec_generator import LeakageAuditResult, save_leakage_audit_report
from pipeline.stage3_packager import PackagedTask, package_candidate
from pipeline.stage4_verifier import (
    TaskVerificationReport,
    save_verification_reports,
    verify_task,
)

console = Console()


def _load_existing_metadata(results_dir: Path) -> tuple[dict[str, dict], dict[str, LeakageAuditResult]]:
    """Load saved Stage 1 & Stage 2 metadata when running `--verify-only`."""
    cands_map: dict[str, dict] = {}
    audits_map: dict[str, LeakageAuditResult] = {}

    mined_path = results_dir / "mined_candidates.json"
    if mined_path.exists():
        data = json.loads(mined_path.read_text(encoding="utf-8"))
        for item in data.get("candidates", []):
            cands_map[item["task_slug"]] = item

    audit_path = results_dir / "leakage_audit.json"
    if audit_path.exists():
        data = json.loads(audit_path.read_text(encoding="utf-8"))
        for item in data.get("audits", []):
            audits_map[item["task_slug"]] = LeakageAuditResult(**item)

    return cands_map, audits_map


def _print_task_verdict(rep: TaskVerificationReport) -> None:
    status = "[bold green]ALL GATES PASS[/bold green]" if rep.all_gates_verified else "[bold red]FAILED[/bold red]"
    mut = rep.gate25_mutation_metrics
    mut_str = f"{mut.get('killed_mutants', 0)}/{mut.get('total_mutants', 0)} ({mut.get('mutation_kill_rate', 0.0) * 100:.0f}%)"
    fc = (rep.gate3_metrics.get("failure_classification") or {}).get("category") or "Solved"
    console.print(
        f"  [{rep.task_slug}] -> {status} | "
        f"Lint={'OK' if rep.gate0_harbor_lint_passed else 'FAIL'} | "
        f"Leaks={rep.gate0_leakage_count} | Spec={rep.spec_completeness_score:.0f}/100 | "
        f"nop={rep.gate1_metrics['reward']} | oracle={rep.gate2_metrics['reward']} | "
        f"MutKill={mut_str} | Base={rep.gate3_metrics['reward']} ({fc})"
    )


def run_pipeline(
    config: PipelineConfig,
    *,
    clean_tasks: bool = True,
    verify: bool = True,
    run_gate3: bool = True,
    run_mutation: bool = True,
    verify_only: bool = False,
    pinned_shas: list[str] | None = None,
    max_workers: int = 3,
) -> dict:
    """Execute the complete 4-Stage Harbor v0.25.0 Coding Task Factory pipeline."""
    console.print(
        Panel.fit(
            "[bold cyan]Click Harbor Task Factory (Harbor v0.25.0)[/bold cyan]\n"
            "4-Archetype AST Mining -> Zero-Leakage + Spec Scorer -> Harbor Packager -> 4-Gate + Mutation Harness",
            border_style="cyan",
        )
    )

    packaged: list[PackagedTask] = []

    if not verify_only:
        # ── Stage 1: AST Analyzer & Novel Feature Synthesizer ────────────
        console.rule(
            f"[bold yellow]Stage 1 — AST Novel Feature Synthesizer & Complexity Calibrator (pallets/click@{config.base_tag})"
        )
        repo = ensure_repo_cloned(config.repo_url, config.repo_cache_dir)
        all_candidates = mine_candidates(config)
        selected: list[MinedCandidate] = select_diverse_top_candidates(
            all_candidates,
            config.num_tasks,
            pinned_slugs=pinned_shas,
        )
        save_mined_candidates(selected, config.results_dir / "mined_candidates.json")
        ast_graphs_dir = config.results_dir / "ast_graphs"
        if ast_graphs_dir.exists():
            shutil.rmtree(ast_graphs_dir)
        export_ast_call_graphs(selected, ast_graphs_dir)

        mine_table = Table(
            title=f"Synthesized {len(selected)} Non-Upstream pallets/click@{config.base_tag} Feature Tasks"
        )
        mine_table.add_column("Task Slug", style="cyan")
        mine_table.add_column("Archetype", style="magenta")
        mine_table.add_column("Diff")
        mine_table.add_column("ΔCC", justify="right")
        mine_table.add_column("Coupling", justify="right")
        mine_table.add_column("F2P/P2P", justify="right")
        mine_table.add_column("AST Score", justify="right", style="green")
        for c in selected:
            mine_table.add_row(
                c.task_slug,
                c.archetype,
                c.difficulty,
                f"{c.cyclomatic_complexity_delta:+d}",
                f"{c.cross_file_coupling_score:.1f}",
                f"{len(c.fail_to_pass_tests)}/{len(c.pass_to_pass_tests)}",
                f"{c.ast_complexity_score:.2f}",
            )
        console.print(mine_table)

        # ── Stages 2 & 3: Anti-Leakage Spec + Completeness + Packager ───
        console.rule("[bold yellow]Stages 2 & 3 — Anti-Leakage AST Scrubber, Spec Scorer & Harbor Packager")
        if clean_tasks and config.tasks_dir.exists():
            shutil.rmtree(config.tasks_dir)
        config.tasks_dir.mkdir(parents=True, exist_ok=True)

        audits: list[LeakageAuditResult] = []
        for cand in selected:
            pkg = package_candidate(repo, cand, config)
            packaged.append(pkg)
            audits.append(pkg.leakage_audit)
            console.print(
                f"  [green]✓[/green] Packaged [bold]{pkg.task_slug}[/bold] "
                f"({cand.archetype} | {cand.difficulty} | F2P={pkg.extracted_test_count} P2P={pkg.pass_to_pass_count} | "
                f"leaks={pkg.leakage_audit.total_leaks} | spec={pkg.leakage_audit.spec_completeness_score:.0f}/100)"
            )

        save_leakage_audit_report(audits, config.results_dir / "leakage_audit.json")

    if not verify:
        console.print("\n[bold green]Generation complete (--no-verify specified).[/bold green]")
        return {"packaged_tasks": [p.task_slug for p in packaged]}

    # ── Stage 4: Multi-Gate + Mutation Automated Verification Harness ────
    console.rule("[bold yellow]Stage 4 — Harbor v0.25.0 Multi-Gate + AST Mutation Verification Harness")
    cands_map, audits_map = _load_existing_metadata(config.results_dir)
    task_dirs = sorted(
        p for p in config.tasks_dir.iterdir() if p.is_dir() and (p / "task.toml").exists()
    )

    reports_by_slug: dict[str, TaskVerificationReport] = {}
    if task_dirs:
        console.print(f"\n[bold]Verifying {len(task_dirs)} tasks concurrently (workers={max_workers})...[/bold]")
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            fut_map = {
                pool.submit(
                    verify_task,
                    tdir,
                    cands_map.get(tdir.name, {}),
                    audits_map.get(tdir.name),
                    config,
                    run_gate3,
                    run_mutation,
                ): tdir
                for tdir in task_dirs
            }
            for fut in as_completed(fut_map):
                rep = fut.result()
                reports_by_slug[rep.task_slug] = rep
                _print_task_verdict(rep)

    reports = [reports_by_slug[tdir.name] for tdir in task_dirs]
    payload = save_verification_reports(reports, config.results_dir)

    summary_table = Table(title="Stage 4 — Harbor v0.25.0 Full Verification & Mutation Matrix")
    summary_table.add_column("Task Slug", style="cyan")
    summary_table.add_column("Archetype")
    summary_table.add_column("Spec")
    summary_table.add_column("Gate 1: nop (P2P·F2P)")
    summary_table.add_column("Gate 2: oracle (P2P·F2P)")
    summary_table.add_column("Gate 2.5: MutKill")
    summary_table.add_column("Gate 3: Baseline")
    summary_table.add_column("Verdict")

    for r in reports:
        g1m = r.gate1_metrics
        g2m = r.gate2_metrics
        g1 = (
            f"[green]{g1m['reward']} ({g1m['p2p_passed']}/{g1m['p2p_total']}·{g1m['f2p_passed']}/{g1m['f2p_total']})[/green]"
            if r.gate1_fail_to_pass_passed
            else f"[red]{g1m['reward']}[/red]"
        )
        g2 = (
            f"[green]{g2m['reward']} ({g2m['p2p_passed']}/{g2m['p2p_total']}·{g2m['f2p_passed']}/{g2m['f2p_total']})[/green]"
            if r.gate2_oracle_pass_passed
            else f"[red]{g2m['reward']}[/red]"
        )
        m = r.gate25_mutation_metrics
        mut_pct = f"{m.get('killed_mutants', 0)}/{m.get('total_mutants', 0)} ({m.get('mutation_kill_rate', 0.0) * 100:.0f}%)"
        g25 = f"[green]{mut_pct}[/green]" if r.gate25_mutation_passed else f"[red]{mut_pct}[/red]"
        fc = (r.gate3_metrics.get("failure_classification") or {}).get("category") or "Solved"
        g3_rew = r.gate3_metrics["reward"]
        g3 = f"[green]{g3_rew} (Solved)[/green]" if (g3_rew or 0) >= 1.0 else f"[yellow]{g3_rew} ({fc})[/yellow]"
        ov = "[bold green]VERIFIED[/bold green]" if r.all_gates_verified else "[bold red]FAILED[/bold red]"
        summary_table.add_row(
            r.task_slug,
            r.archetype,
            f"{r.spec_completeness_score:.0f}/100",
            g1,
            g2,
            g25,
            g3,
            ov,
        )

    console.print("\n")
    console.print(summary_table)
    console.print(
        f"\n[bold]Artifacts saved:[/bold]\n"
        f"  - Tasks:       {config.tasks_dir}\n"
        f"  - Report:      {config.results_dir / 'report.json'}\n"
        f"  - Leaderboard: {config.results_dir / 'leaderboard.csv'}\n"
        f"  - AST Graphs:  {config.results_dir / 'ast_graphs'}\n"
        f"  - Audits:      {config.results_dir / 'leakage_audit.json'}"
    )
    return payload


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Automated Harbor v0.25.0 Novel Feature Task Factory for pallets/click@8.5.1"
    )
    parser.add_argument("--num-tasks", type=int, default=8, help="Number of archetype-balanced feature tasks to synthesize & package (default: 8)")
    parser.add_argument("--workers", type=int, default=4, help="Concurrent Docker verification workers (default: 4)")
    parser.add_argument("--no-verify", action="store_true", help="Skip Stage 4 Docker/Harbor verification")
    parser.add_argument("--skip-gate3", action="store_true", help="Skip Gate 3 baseline agent benchmark")
    parser.add_argument("--skip-mutation", action="store_true", help="Skip Gate 2.5 AST mutation testing")
    parser.add_argument("--verify-only", action="store_true", help="Only run Stage 4 verification on existing tasks/")
    parser.add_argument("--keep-existing", action="store_true", help="Do not clean tasks/ before packaging")
    parser.add_argument("--model", type=str, default=None, help="Optional single LLM model for Stage 2 polish & Gate 3 agent")
    parser.add_argument(
        "--eval-models",
        type=str,
        default=",".join(DEFAULT_EVAL_MODELS),
        help="Comma-separated Gate 3 evaluation models (default: gemini-2.5-flash,gemini-2.5-pro)",
    )
    parser.add_argument("--repeat-k", type=int, default=3, help="Repeatability determinism audit passes (default: 3)")
    parser.add_argument("--zod-proof", action="store_true", help="Also generate 2nd-codebase colinhacks/zod Harbor v0.25.0 proof")
    parser.add_argument("--tasks", "--commits", dest="tasks", nargs="*", default=None, help="Optional explicit task slug prefixes to package")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    eval_models = [m.strip() for m in (args.eval_models or "").split(",") if m.strip()]
    config = PipelineConfig(
        num_tasks=args.num_tasks,
        llm_model=args.model,
        eval_models=eval_models or list(DEFAULT_EVAL_MODELS),
        repeat_k=args.repeat_k,
    )
    if args.zod_proof:
        zod_res = generate_zod_proof(results_dir=config.results_dir)
        console.print(
            f"[bold green]✓ Generated {zod_res['task_count']} colinhacks/zod@{zod_res['base_tag']} "
            f"TypeScript Harbor tasks -> results/zod_proof.json[/bold green]"
        )
    result = run_pipeline(
        config,
        clean_tasks=not args.keep_existing,
        verify=not args.no_verify,
        run_gate3=not args.skip_gate3,
        run_mutation=not args.skip_mutation,
        verify_only=args.verify_only,
        pinned_shas=args.tasks,
        max_workers=args.workers,
    )
    compute_diversity_and_repeatability(results_dir=config.results_dir, repeat_k=config.repeat_k)
    summary = result.get("summary")
    if summary and summary["fully_verified_tasks"] < summary["total_tasks"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
