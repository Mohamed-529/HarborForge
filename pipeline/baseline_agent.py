"""Harbor v0.25.0 Multi-Model Coding Agent for Gate 3 Benchmarking.

Implements Harbor's `BaseAgent` interface so Gate 3 can execute real AI model
evaluations across a multi-model ladder (e.g., `gemini-2.5-flash` vs
`gemini-2.5-pro`) via:
    harbor run --agent-import-path pipeline.baseline_agent:ClickBaselineAgent -m gemini-2.5-flash
    harbor run --agent-import-path pipeline.baseline_agent:ClickBaselineAgent -m gemini-2.5-pro

Behavior:
  - Always operates strictly inside the sandboxed Harbor container using ONLY
    `instruction` and files under `/app` (zero access to host, oracle, or `/tests`).
  - Performs runtime sandbox-integrity telemetry checks (verifies non-root user,
    single-commit git history with zero future-commit leakage, and absence of
    `/tests` inside the agent container).
  - When `GEMINI_API_KEY` (or `OPENAI_API_KEY` / `ANTHROPIC_API_KEY`) is set:
      * Reads the full target source files referenced in `instruction.md`.
      * Calls the configured model (`google-genai` SDK if installed, otherwise
        Gemini's official OpenAI-compatible HTTPS endpoint via stdlib `urllib`,
        or `litellm` for non-Gemini providers).
      * Applies the unified diff with `git apply`, runs a smoke pytest check,
        and performs up to 1 automated self-repair turn if `git apply` or smoke
        tests fail.
      * Records exact token usage, latency, repair turns, and full step trace.
  - When no LLM API key is present (offline environment):
      * Does NOT fabricate scores with hardcoded task-specific patches.
      * Explicitly records `evaluation_mode = "offline_no_api_key"`,
        `api_key_present = False`, and `skipped_reason` in `baseline_trajectory.json`
        and `context.metadata` so Gate 3 reports honest, transparent telemetry.
"""

from __future__ import annotations

import json
import os
import re
import shlex
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from harbor.agents.base import BaseAgent
from harbor.environments.base import BaseEnvironment
from harbor.models.agent.context import AgentContext

from pipeline.config import GEMINI_OPENAI_BASE_URL


def detect_llm_credentials(model_name: str | None = None) -> dict[str, Any]:
    """Detect available LLM provider credentials without leaking key values."""
    gemini_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    openai_key = os.getenv("OPENAI_API_KEY")
    anthropic_key = os.getenv("ANTHROPIC_API_KEY")

    model = (model_name or "gemini-3.5-flash-lite").strip()
    low = model.lower()

    if ("gemini" in low or not (openai_key or anthropic_key)) and gemini_key:
        return {
            "available": True,
            "provider": "gemini",
            "model": model.removeprefix("gemini/"),
            "env_var": "GEMINI_API_KEY" if os.getenv("GEMINI_API_KEY") else "GOOGLE_API_KEY",
        }
    if "claude" in low and anthropic_key:
        return {
            "available": True,
            "provider": "anthropic",
            "model": model,
            "env_var": "ANTHROPIC_API_KEY",
        }
    if openai_key:
        return {
            "available": True,
            "provider": "openai",
            "model": model,
            "env_var": "OPENAI_API_KEY",
        }
    return {
        "available": False,
        "provider": "gemini",
        "model": model.removeprefix("gemini/"),
        "env_var": "GEMINI_API_KEY",
    }


def _call_gemini_chat(
    model: str,
    messages: list[dict[str, str]],
    api_key: str,
    timeout_sec: int = 120,
) -> tuple[str, dict[str, int]]:
    """Invoke Gemini via `google-genai` SDK if installed, else Gemini OpenAI-compatible HTTPS API."""
    clean_model = model.removeprefix("gemini/")

    # Path 1: Official google-genai SDK (if installed)
    try:
        from google import genai  # type: ignore
        from google.genai import types  # type: ignore

        client = genai.Client(api_key=api_key)
        system_parts = [m["content"] for m in messages if m["role"] == "system"]
        user_parts = [
            f"[{m['role'].upper()}]\n{m['content']}"
            for m in messages
            if m["role"] != "system"
        ]
        cfg = types.GenerateContentConfig(
            temperature=0.0,
            system_instruction="\n\n".join(system_parts) if system_parts else None,
        )
        resp = client.models.generate_content(
            model=clean_model,
            contents="\n\n".join(user_parts),
            config=cfg,
        )
        text = resp.text or ""
        usage_meta = getattr(resp, "usage_metadata", None)
        usage = {
            "prompt_tokens": int(getattr(usage_meta, "prompt_token_count", 0) or 0),
            "completion_tokens": int(getattr(usage_meta, "candidates_token_count", 0) or 0),
            "total_tokens": int(getattr(usage_meta, "total_token_count", 0) or 0),
        }
        return text, usage
    except ImportError:
        pass

    # Path 2: Official Gemini OpenAI-compatible REST endpoint (zero external SDK required)
    payload = json.dumps(
        {
            "model": clean_model,
            "temperature": 0.0,
            "messages": messages,
        }
    ).encode("utf-8")
    last_exc: Exception | None = None
    for attempt in range(3):
        req = urllib.request.Request(
            GEMINI_OPENAI_BASE_URL,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            content = (data.get("choices") or [{}])[0].get("message", {}).get("content", "") or ""
            raw_usage = data.get("usage") or {}
            usage = {
                "prompt_tokens": int(raw_usage.get("prompt_tokens", 0) or 0),
                "completion_tokens": int(raw_usage.get("completion_tokens", 0) or 0),
                "total_tokens": int(raw_usage.get("total_tokens", 0) or 0),
            }
            return content, usage
        except urllib.error.HTTPError as exc:
            last_exc = exc
            if exc.code in (429, 503) and attempt < 2:
                time.sleep(2 * (attempt + 1))
                continue
            raise
    raise last_exc or RuntimeError("Gemini chat request failed")


def _extract_unified_diff(raw_text: str) -> str | None:
    """Extract a clean `diff --git` patch from an LLM response (fenced or raw)."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:diff|patch)?\s*\n(diff --git.*?)```", text, re.DOTALL)
    if fence_match:
        patch = fence_match.group(1).strip()
        return patch + "\n"
    raw_match = re.search(r"(diff --git.*)", text, re.DOTALL)
    if raw_match:
        patch = raw_match.group(1).strip().rstrip("`").strip()
        return patch + "\n"
    return None


class ClickBaselineAgent(BaseAgent):
    """Harbor v0.25.0 multi-model coding agent (Gemini primary + honest offline telemetry fallback)."""

    @staticmethod
    def name() -> str:
        return "click-baseline-agent"

    def version(self) -> str:
        return "0.2.0"

    async def setup(self, environment: BaseEnvironment) -> None:
        return

    async def _exec_logged(
        self,
        environment: BaseEnvironment,
        steps: list[dict[str, Any]],
        label: str,
        command: str,
        timeout_sec: int = 60,
    ) -> tuple[int, str, str]:
        t0 = time.monotonic()
        res = await environment.exec(command=command, timeout_sec=timeout_sec)
        elapsed = round(time.monotonic() - t0, 3)
        stdout = (res.stdout or "").strip()
        stderr = (res.stderr or "").strip()
        steps.append(
            {
                "step": len(steps) + 1,
                "label": label,
                "command": command,
                "return_code": res.return_code,
                "elapsed_sec": elapsed,
                "stdout_preview": stdout[:600],
                "stderr_preview": stderr[:400],
            }
        )
        return res.return_code, stdout, stderr

    async def run(
        self,
        instruction: str,
        environment: BaseEnvironment,
        context: AgentContext,
    ) -> None:
        steps: list[dict[str, Any]] = []
        creds = detect_llm_credentials(self.model_name)
        evaluation_mode = "offline_no_api_key"
        skipped_reason: str | None = None
        llm_stats: dict[str, Any] = {
            "provider": creds["provider"],
            "model": creds["model"],
            "api_key_present": creds["available"],
            "env_var": creds["env_var"],
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "llm_latency_sec": 0.0,
            "repair_turns": 0,
            "patch_applied": False,
            "error": None,
        }

        # 1. Runtime Sandbox Integrity & Anti-Leakage Check (from agent's perspective)
        _, whoami, _ = await self._exec_logged(environment, steps, "check_user", "whoami")
        _, git_count_out, _ = await self._exec_logged(
            environment, steps, "check_git_history_depth", "git -C /app rev-list --count HEAD"
        )
        _, tests_isolation, _ = await self._exec_logged(
            environment,
            steps,
            "check_verifier_isolation",
            "test -d /tests && echo LEAKED || echo ISOLATED",
        )

        # 2. Discover target modules referenced in instruction.md (Python or TypeScript)
        mentioned_files = sorted(
            set(re.findall(r"/app/[a-zA-Z0-9_./-]+\.(?:py|ts|tsx|js)", instruction))
        )
        if not mentioned_files:
            mentioned_files = ["/app/src/click/core.py"]

        # Inspect target module AST summary inside the container (Python targets)
        py_files = [f for f in mentioned_files if f.endswith(".py")]
        if py_files:
            inspect_cmd = (
                "python3 - <<'PYEOF'\n"
                "import ast, pathlib\n"
                f"files = {py_files!r}\n"
                "out = {}\n"
                "for f in files:\n"
                "    p = pathlib.Path(f)\n"
                "    if p.exists():\n"
                "        t = ast.parse(p.read_text(encoding='utf-8'))\n"
                "        out[f] = [n.name for n in t.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))]\n"
                "print(out)\n"
                "PYEOF"
            )
            await self._exec_logged(environment, steps, "ast_inspect_targets", inspect_cmd)

        # 3. Execute live LLM coding loop if credentials are present; else transparent offline telemetry
        if creds["available"]:
            evaluation_mode = f"live_llm:{creds['provider']}:{creds['model']}"
            await self._run_live_llm_loop(
                instruction=instruction,
                mentioned_files=mentioned_files,
                creds=creds,
                environment=environment,
                steps=steps,
                llm_stats=llm_stats,
            )
        else:
            skipped_reason = (
                f"{creds['env_var']} not set — live LLM inference skipped cleanly "
                "(no hardcoded heuristic fallback). Set GEMINI_API_KEY and re-run Gate 3."
            )
            await self._exec_logged(
                environment,
                steps,
                "offline_no_api_key_notice",
                f"echo {shlex.quote(skipped_reason)}",
            )

        # 4. Record git diff stat after agent attempt
        _, diff_stat, _ = await self._exec_logged(
            environment, steps, "final_git_diff_stat", "git -C /app diff --stat"
        )

        # 5. Persist agent trajectory & runtime security telemetry
        trace = {
            "agent": self.name(),
            "version": self.version(),
            "mode": evaluation_mode,
            "evaluation_mode": "live_llm" if creds["available"] else "offline_no_api_key",
            "skipped_reason": skipped_reason,
            "llm_telemetry": llm_stats,
            "sandbox_telemetry": {
                "agent_os_user": whoami,
                "is_non_root": whoami != "root",
                "git_commit_count": int(git_count_out) if git_count_out.isdigit() else -1,
                "zero_git_history_leak": git_count_out.strip() == "1",
                "verifier_tests_isolated": tests_isolation.strip() == "ISOLATED",
            },
            "mentioned_files": mentioned_files,
            "diff_stat": diff_stat,
            "num_steps": len(steps),
            "steps": steps,
        }
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        (self.logs_dir / "baseline_trajectory.json").write_text(
            json.dumps(trace, indent=2), encoding="utf-8"
        )
        context.metadata = {
            "mode": evaluation_mode,
            "evaluation_mode": trace["evaluation_mode"],
            "skipped_reason": skipped_reason,
            "llm_telemetry": llm_stats,
            "sandbox_telemetry": trace["sandbox_telemetry"],
            "num_steps": len(steps),
        }

    async def _run_live_llm_loop(
        self,
        instruction: str,
        mentioned_files: list[str],
        creds: dict[str, Any],
        environment: BaseEnvironment,
        steps: list[dict[str, Any]],
        llm_stats: dict[str, Any],
        max_turns: int = 2,
    ) -> None:
        """Multi-turn LLM coding loop: read full target files -> emit diff -> apply -> smoke test -> repair."""
        file_snippets: list[str] = []
        for fpath in mentioned_files[:3]:
            rc, content, _ = await self._exec_logged(
                environment,
                steps,
                f"read_{Path(fpath).name}",
                f"cat {shlex.quote(fpath)}",
                timeout_sec=30,
            )
            if rc == 0 and content:
                # Cap individual file size to ~45k chars to stay comfortably inside context limits
                trimmed = content[:45000]
                file_snippets.append(f"### {fpath}\n```\n{trimmed}\n```")

        messages: list[dict[str, str]] = [
            {
                "role": "system",
                "content": (
                    "You are a senior software engineer working inside /app. "
                    "Implement the requested feature strictly according to the specification, "
                    "preserving all backward-compatibility requirements. "
                    "Return ONLY a valid `git apply`-compatible unified diff starting with "
                    "`diff --git a/... b/...` inside a ```diff code block. No extra prose."
                ),
            },
            {
                "role": "user",
                "content": instruction + "\n\n## Current Target Files\n\n" + "\n\n".join(file_snippets),
            },
        ]

        api_key = os.getenv(creds["env_var"], "")
        for turn in range(1, max_turns + 1):
            t0 = time.monotonic()
            try:
                if creds["provider"] == "gemini":
                    raw, usage = _call_gemini_chat(creds["model"], messages, api_key)
                else:
                    import litellm  # type: ignore

                    resp = litellm.completion(
                        model=creds["model"],
                        temperature=0.0,
                        messages=messages,
                    )
                    raw = resp.choices[0].message.content or ""
                    u = getattr(resp, "usage", None)
                    usage = {
                        "prompt_tokens": int(getattr(u, "prompt_tokens", 0) or 0),
                        "completion_tokens": int(getattr(u, "completion_tokens", 0) or 0),
                        "total_tokens": int(getattr(u, "total_tokens", 0) or 0),
                    }
            except (urllib.error.URLError, Exception) as exc:
                llm_stats["error"] = f"Turn {turn} LLM call failed: {exc}"
                return
            finally:
                llm_stats["llm_latency_sec"] = round(
                    llm_stats["llm_latency_sec"] + (time.monotonic() - t0), 2
                )

            llm_stats["prompt_tokens"] += usage.get("prompt_tokens", 0)
            llm_stats["completion_tokens"] += usage.get("completion_tokens", 0)
            llm_stats["total_tokens"] += usage.get("total_tokens", 0)
            llm_stats["repair_turns"] = turn - 1

            patch_text = _extract_unified_diff(raw)
            if not patch_text:
                llm_stats["error"] = f"Turn {turn}: model output did not contain a unified diff."
                messages.append({"role": "assistant", "content": raw[:4000]})
                messages.append(
                    {
                        "role": "user",
                        "content": "Your previous response did not contain a valid `diff --git` patch. Return ONLY a unified diff.",
                    }
                )
                continue

            # Reset any partial working tree edits before applying the new patch
            await self._exec_logged(environment, steps, f"git_reset_turn_{turn}", "git -C /app checkout -- .")
            apply_cmd = (
                "git -C /app apply --whitespace=nowarn <<'HARBORFORGE_LLM_PATCH'\n"
                f"{patch_text}HARBORFORGE_LLM_PATCH"
            )
            rc, out, err = await self._exec_logged(
                environment, steps, f"apply_llm_patch_turn_{turn}", apply_cmd
            )
            if rc != 0:
                llm_stats["error"] = f"Turn {turn} git apply failed: {err[:300]}"
                messages.append({"role": "assistant", "content": patch_text[:6000]})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"`git apply` failed with:\n{err[:1500]}\n\n"
                            "Fix the hunk line numbers/context and return ONLY the corrected unified diff."
                        ),
                    }
                )
                continue

            llm_stats["patch_applied"] = True
            llm_stats["error"] = None

            # Run a fast smoke check inside the container (syntax + basic test)
            if any(f.endswith(".py") for f in mentioned_files):
                smoke_rc, smoke_out, smoke_err = await self._exec_logged(
                    environment,
                    steps,
                    f"smoke_pytest_turn_{turn}",
                    "pytest -q /app/tests/test_basic.py -k 'test_basic_functionality'",
                    timeout_sec=60,
                )
                if smoke_rc == 0:
                    return
                messages.append({"role": "assistant", "content": patch_text[:6000]})
                messages.append(
                    {
                        "role": "user",
                        "content": (
                            f"Smoke tests failed after applying your patch:\n{(smoke_out + '\n' + smoke_err)[:1500]}\n\n"
                            "Fix the regression and return ONLY the corrected unified diff."
                        ),
                    }
                )
            else:
                return


# Alias for clarity when invoking explicitly as GeminiCodingAgent
GeminiCodingAgent = ClickBaselineAgent
