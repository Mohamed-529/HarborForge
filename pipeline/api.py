"""FastAPI Observability Dashboard & Pipeline Orchestrator for Click Harbor Task Factory.

Serves the interactive web UI (`dashboard/index.html`) on `/` alongside REST
endpoints for live task inspection, AST dependency graphs, 4-gate + mutation
verification matrices, exportable CSV/JSON leaderboards, and live pipeline runs.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from dataclasses import asdict
from generate import run_pipeline
from pipeline.baseline_agent import detect_llm_credentials
from pipeline.config import (
    DEFAULT_EVAL_MODELS,
    DEFAULT_RESULTS_DIR,
    DEFAULT_TASKS_DIR,
    PROJECT_ROOT,
    ZOD_REPO_URL,
    PipelineConfig,
)
from pipeline.diversity_repeatability import compute_diversity_and_repeatability
from pipeline.dynamic_synthesizer import forge_dynamic_task, generate_zod_proof

DASHBOARD_DIR = PROJECT_ROOT / "dashboard"

app = FastAPI(
    title="Click Harbor Task Factory — Observability Studio",
    version="0.2.0",
    description="Automated AST-driven Harbor v0.25.0 Coding Task Factory, Mutation Harness & Benchmark Dashboard",
)

if DASHBOARD_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(DASHBOARD_DIR)), name="static")

_pipeline_lock = threading.Lock()
_pipeline_state: dict[str, Any] = {
    "running": False,
    "started_at": None,
    "finished_at": None,
    "num_tasks": 8,
    "verify": True,
    "last_status": "idle",
    "error": None,
}


class GenerateRequest(BaseModel):
    num_tasks: int = Field(default=8, ge=1, le=12)
    verify: bool = Field(default=False)
    run_gate3: bool = Field(default=True)
    run_mutation: bool = Field(default=True)
    llm_model: str | None = Field(default=None)


class ForgeRequest(BaseModel):
    repo_url: str = Field(default=ZOD_REPO_URL)
    archetype: str = Field(default="validation_and_type_ux")
    model_name: str | None = Field(default=None)


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise HTTPException(status_code=404, detail=f"Artifact not generated yet: {path.name}")
    return json.loads(path.read_text(encoding="utf-8"))


def _read_optional_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


def _read_optional_text(path: Path) -> str:
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8", errors="replace")


def _find_trial_file(job_dir: Path, rel_path: str) -> str:
    if not job_dir.exists():
        return ""
    for child in sorted(job_dir.iterdir()):
        if child.is_dir():
            target = child / rel_path
            if target.exists():
                return target.read_text(encoding="utf-8", errors="replace")
    return ""


@app.get("/", include_in_schema=False)
def serve_dashboard():
    index_path = DASHBOARD_DIR / "index.html"
    if not index_path.exists():
        raise HTTPException(status_code=404, detail="Dashboard index.html not found.")
    return FileResponse(str(index_path), media_type="text/html")


@app.get("/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "harbor_version": "0.25.0",
        "target_repo": "pallets/click",
        "base_tag": "8.5.1",
    }


@app.get("/api/overview")
def api_overview() -> dict[str, Any]:
    """Unified dashboard payload with report, mined candidates, audits, and job status."""
    report = _read_optional_json(DEFAULT_RESULTS_DIR / "report.json")
    mined = _read_optional_json(DEFAULT_RESULTS_DIR / "mined_candidates.json")
    audits = _read_optional_json(DEFAULT_RESULTS_DIR / "leakage_audit.json")
    return {
        "harbor_version": "0.25.0",
        "target_repo": "pallets/click",
        "base_tag": (report or {}).get("base_tag", "8.5.1"),
        "base_commit_sha": (report or {}).get("base_commit_sha", "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"),
        "pipeline_state": _pipeline_state,
        "report": report,
        "mined": mined,
        "audits": audits,
    }


@app.get("/tasks")
@app.get("/api/tasks")
def list_tasks() -> dict[str, Any]:
    if not DEFAULT_TASKS_DIR.exists():
        return {"count": 0, "tasks": []}
    report = _read_optional_json(DEFAULT_RESULTS_DIR / "report.json") or {}
    report_by_slug = {t["task_slug"]: t for t in report.get("tasks", [])}
    tasks = []
    for tdir in sorted(DEFAULT_TASKS_DIR.iterdir()):
        if tdir.is_dir() and (tdir / "task.toml").exists():
            rmeta = report_by_slug.get(tdir.name, {})
            tasks.append(
                {
                    "task_slug": tdir.name,
                    "base_tag": rmeta.get("base_tag", "8.5.1"),
                    "upstream_absent_verified": rmeta.get("upstream_absent_verified", True),
                    "archetype": rmeta.get("archetype", "unknown"),
                    "difficulty": rmeta.get("difficulty", "medium"),
                    "spec_completeness_score": rmeta.get("spec_completeness_score"),
                    "mutation_kill_rate": (rmeta.get("gate25_mutation_metrics") or {}).get("mutation_kill_rate"),
                    "all_gates_verified": rmeta.get("all_gates_verified"),
                    "has_instruction": (tdir / "instruction.md").exists(),
                    "has_oracle": (tdir / "solution" / "solve.sh").exists(),
                    "has_separate_verifier": (tdir / "tests" / "Dockerfile").exists(),
                    "has_swe_bench_lists": (tdir / "tests" / "fail_to_pass.json").exists()
                    and (tdir / "tests" / "pass_to_pass.json").exists(),
                }
            )
    return {"count": len(tasks), "tasks": tasks}


@app.get("/api/tasks/{slug}/files")
def get_task_files(slug: str) -> dict[str, Any]:
    """Return task source bundle, SWE-bench test lists, live reward.txt outputs, trajectory, and AST call-graph."""
    if "/" in slug or "\\" in slug or ".." in slug:
        raise HTTPException(status_code=400, detail="Invalid task slug.")
    tdir = DEFAULT_TASKS_DIR / slug
    if not tdir.is_dir() or not (tdir / "task.toml").exists():
        raise HTTPException(status_code=404, detail=f"Task not found: {slug}")

    jobs_root = DEFAULT_RESULTS_DIR / "harbor_jobs"
    ast_graph = _read_optional_json(DEFAULT_RESULTS_DIR / "ast_graphs" / f"{slug}.json")

    return {
        "task_slug": slug,
        "files": {
            "instruction.md": _read_optional_text(tdir / "instruction.md"),
            "task.toml": _read_optional_text(tdir / "task.toml"),
            "solution/solve.sh": _read_optional_text(tdir / "solution" / "solve.sh"),
            "tests/test_outputs.py": _read_optional_text(tdir / "tests" / "test_outputs.py"),
            "tests/fail_to_pass.json": _read_optional_text(tdir / "tests" / "fail_to_pass.json"),
            "tests/pass_to_pass.json": _read_optional_text(tdir / "tests" / "pass_to_pass.json"),
            "tests/grade.py": _read_optional_text(tdir / "tests" / "grade.py"),
            "tests/test.sh": _read_optional_text(tdir / "tests" / "test.sh"),
            "environment/Dockerfile": _read_optional_text(tdir / "environment" / "Dockerfile"),
            "tests/Dockerfile": _read_optional_text(tdir / "tests" / "Dockerfile"),
        },
        "rewards": {
            "gate1_nop_reward_txt": _find_trial_file(jobs_root / "gate1_nop" / slug, "verifier/reward.txt").strip(),
            "gate2_oracle_reward_txt": _find_trial_file(jobs_root / "gate2_oracle" / slug, "verifier/reward.txt").strip(),
            "gate3_baseline_reward_txt": _find_trial_file(jobs_root / "gate3_baseline" / slug, "verifier/reward.txt").strip(),
            "gate2_oracle_stdout": _find_trial_file(jobs_root / "gate2_oracle" / slug, "verifier/test-stdout.txt")[:4000],
            "gate3_baseline_trace": _find_trial_file(jobs_root / "gate3_baseline" / slug, "agent/baseline_trajectory.json"),
        },
        "ast_graph": ast_graph,
    }


@app.get("/api/leaderboard.csv")
def export_leaderboard_csv():
    csv_path = DEFAULT_RESULTS_DIR / "leaderboard.csv"
    if not csv_path.exists():
        raise HTTPException(status_code=404, detail="leaderboard.csv not generated yet.")
    return PlainTextResponse(
        content=csv_path.read_text(encoding="utf-8"),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="click-harbor-leaderboard.csv"'},
    )


@app.get("/api/leaderboard.json")
def export_leaderboard_json() -> dict[str, Any]:
    report = _read_json(DEFAULT_RESULTS_DIR / "report.json")
    return {
        "generated_at": report.get("generated_at"),
        "harbor_version": report.get("harbor_version"),
        "target_repository": report.get("target_repository"),
        "summary": report.get("summary"),
        "pass_at_1_matrix": report.get("pass_at_1_matrix"),
        "failure_taxonomy": report.get("failure_taxonomy"),
        "archetype_distribution": report.get("archetype_distribution"),
        "difficulty_distribution": report.get("difficulty_distribution"),
    }


@app.get("/candidates")
def get_mined_candidates() -> dict[str, Any]:
    return _read_json(DEFAULT_RESULTS_DIR / "mined_candidates.json")


@app.get("/audits/leakage")
def get_leakage_audit() -> dict[str, Any]:
    return _read_json(DEFAULT_RESULTS_DIR / "leakage_audit.json")


@app.get("/reports/latest")
def get_latest_report() -> dict[str, Any]:
    return _read_json(DEFAULT_RESULTS_DIR / "report.json")


@app.get("/api/pipeline/status")
def get_pipeline_status() -> dict[str, Any]:
    return _pipeline_state


def _run_pipeline_bg(req: GenerateRequest) -> None:
    try:
        cfg = PipelineConfig(num_tasks=req.num_tasks, llm_model=req.llm_model)
        run_pipeline(
            cfg,
            verify=req.verify,
            run_gate3=req.run_gate3,
            run_mutation=req.run_mutation,
        )
        _pipeline_state["last_status"] = "completed"
        _pipeline_state["error"] = None
    except Exception as exc:
        _pipeline_state["last_status"] = "error"
        _pipeline_state["error"] = str(exc)
    finally:
        _pipeline_state["running"] = False
        _pipeline_state["finished_at"] = datetime.now(timezone.utc).isoformat()


@app.get("/api/models")
def get_multi_model_status() -> dict[str, Any]:
    """Return multi-model Gate 3 evaluation ladder and Gemini API credential status."""
    creds = detect_llm_credentials(DEFAULT_EVAL_MODELS[0])
    report = _read_optional_json(DEFAULT_RESULTS_DIR / "report.json") or {}
    return {
        "api_key_present": creds["available"],
        "provider": creds["provider"],
        "env_var": creds["env_var"],
        "default_eval_models": list(DEFAULT_EVAL_MODELS),
        "pass_at_1_matrix": report.get("pass_at_1_matrix", []),
    }


@app.get("/api/diversity")
def get_diversity_and_repeatability() -> dict[str, Any]:
    """Return pairwise task diversity matrix, repeatability audit, and 2nd-repo Zod proof."""
    div_path = DEFAULT_RESULTS_DIR / "diversity_repeatability.json"
    zod_path = DEFAULT_RESULTS_DIR / "zod_proof.json"
    if not zod_path.exists():
        generate_zod_proof(results_dir=DEFAULT_RESULTS_DIR)
    if not div_path.exists():
        div_data = compute_diversity_and_repeatability(results_dir=DEFAULT_RESULTS_DIR)
    else:
        div_data = _read_json(div_path)
    return {
        **div_data,
        "zod_proof": _read_optional_json(zod_path),
    }


@app.post("/api/forge")
def live_studio_forge(req: ForgeRequest) -> dict[str, Any]:
    """Live Studio Forge: analyze any Python/TypeScript repo, synthesize & audit a Harbor task."""
    url = req.repo_url.strip()
    if not (url.startswith("https://") or url.startswith("http://")) or any(
        ch in url for ch in (" ", "\n", "\r", ";", "|", "&", "`", "$")
    ):
        raise HTTPException(
            status_code=400,
            detail="Invalid repo_url: must be a clean http(s):// repository URL without whitespace or shell metacharacters.",
        )
    result = forge_dynamic_task(
        repo_url=url,
        archetype=req.archetype,
        model_name=req.model_name,
    )
    # Refresh diversity & repeatability metrics if a new task was packaged
    if result.task_dir:
        compute_diversity_and_repeatability(results_dir=DEFAULT_RESULTS_DIR)
    return asdict(result)


@app.post("/pipeline/run")
@app.post("/api/pipeline/run")
def trigger_pipeline(req: GenerateRequest) -> dict[str, Any]:
    with _pipeline_lock:
        if _pipeline_state["running"]:
            raise HTTPException(status_code=409, detail="Pipeline run already in progress.")
        _pipeline_state["running"] = True
        _pipeline_state["started_at"] = datetime.now(timezone.utc).isoformat()
        _pipeline_state["finished_at"] = None
        _pipeline_state["num_tasks"] = req.num_tasks
        _pipeline_state["verify"] = req.verify
        _pipeline_state["last_status"] = "running"
        _pipeline_state["error"] = None

    thread = threading.Thread(target=_run_pipeline_bg, args=(req,), daemon=True)
    thread.start()
    return {"accepted": True, "pipeline_state": _pipeline_state}
