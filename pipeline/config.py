"""Central configuration and Harbor v0.25.0 constants for the Click Task Factory."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import shutil

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REPO_URL = "https://github.com/pallets/click.git"
DEFAULT_CACHE_DIR = PROJECT_ROOT / ".cache" / "click"
DEFAULT_TASKS_DIR = PROJECT_ROOT / "tasks"
DEFAULT_RESULTS_DIR = PROJECT_ROOT / "results"

# Official pinned stable release tag of pallets/click where 100% of existing tests pass
BASE_TAG = "8.5.1"
BASE_COMMIT_SHA = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
REPO_LICENSE = "BSD-3-Clause"

# Second official hackathon repository (TypeScript) for multi-repo dynamic factory proof
ZOD_REPO_URL = "https://github.com/colinhacks/zod.git"
ZOD_CACHE_DIR = PROJECT_ROOT / ".cache" / "zod"
ZOD_TASKS_DIR = PROJECT_ROOT / "tasks_zod"

# Default multi-model Gate 3 evaluation ladder (requires GEMINI_API_KEY for live runs)
DEFAULT_EVAL_MODELS = ("gemini-3.1-flash-lite", "gemini-3.5-flash-lite")
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions"

# Pinned base image with explicit SHA-256 digest (passes Harbor v0.25.0 `unpinned-image` lint rule)
PINNED_PYTHON_IMAGE = (
    "python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016"
)
PINNED_NODE_IMAGE = (
    "node:20-slim@sha256:32e8a161717b98f70022a9280005c38a20233022105c0251449203095611a084"
)

# Pinned Python tooling versions (passes Harbor v0.25.0 `unpinned-python-dependency` lint rule)
FLIT_CORE_VERSION = "3.12.0"
PYTEST_VERSION = "8.4.1"
PYTEST_CTRF_VERSION = "0.3.5"

# Harbor v0.25.x schema & metadata constants
HARBOR_SCHEMA_VERSION = "1.4"
HARBOR_PACKAGE_ORG = "click-factory"
HARBOR_AGENT_USER = "agent"
HARBOR_WORKDIR = "/app"

# Author metadata
DEFAULT_AUTHOR_NAME = "Click Harbor Task Factory"
DEFAULT_AUTHOR_EMAIL = "factory@click-harbor.local"


def resolve_harbor_bin() -> Path:
    """Resolve the Harbor CLI executable across Linux/macOS and Windows."""
    candidates = [
        PROJECT_ROOT / ".venv" / "bin" / "harbor",
        PROJECT_ROOT / ".venv" / "Scripts" / "harbor.exe",
        PROJECT_ROOT / ".venv" / "Scripts" / "harbor",
    ]
    for cand in candidates:
        if cand.exists():
            return cand
    found = shutil.which("harbor")
    if found:
        return Path(found)
    return candidates[0]


@dataclass
class PipelineConfig:
    """Runtime configuration for the 4-stage Harbor v0.25.0 Feature Task Factory."""

    repo_url: str = DEFAULT_REPO_URL
    base_tag: str = BASE_TAG
    base_commit_sha: str = BASE_COMMIT_SHA
    repo_cache_dir: Path = DEFAULT_CACHE_DIR
    tasks_dir: Path = DEFAULT_TASKS_DIR
    results_dir: Path = DEFAULT_RESULTS_DIR
    num_tasks: int = 8
    min_mutation_kill_rate: float = 0.65
    verifier_timeout_sec: float = 180.0
    agent_timeout_sec: float = 300.0
    build_timeout_sec: float = 600.0
    harbor_bin: Path = field(default_factory=resolve_harbor_bin)
    llm_model: str | None = None
    eval_models: list[str] = field(default_factory=lambda: list(DEFAULT_EVAL_MODELS))
    repeat_k: int = 1
