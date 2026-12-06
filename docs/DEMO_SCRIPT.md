# HarborForge — 2:45 Demo Recording Director & Voiceover Script

- **Target Runtime:** `2:45` (165 seconds — zero dead air, fast-paced, judge-optimized at 1080p)
- **Pre-Flight Setup (Open these 3 windows before hitting Record):**
  1. **Window 1 — PowerPoint:** `docs/submission_deck.pptx` open in Slide Show mode on **Slide 1**.
  2. **Window 2 — Terminal (PowerShell):** Clean prompt at repo root with `harbor lint` + `pytest` ready.
  3. **Window 3 — Chrome:** Tab A on `http://localhost:8000` (HarborForge Console — **Tab 1: Verification Matrix**), Tab B on `https://github.com/Mohamed-529/HarborForge` (green CI badge visible).

---

## Section 0 — 60-Second Pronunciation & Delivery Warmup (Read Aloud Twice Before Recording)

| Technical Term | Phonetic Pronunciation | Delivery Tip |
| :--- | :--- | :--- |
| **orthogonal** | `or-THOG-uh-nul` | Stress the second syllable cleanly; means "completely independent". |
| **McCabe ΔCC** | `muh-KAYB del-tuh see-see` | Pause a hair between `McCabe` and `Delta C-C`. |
| **Jaccard** | `juh-KARD` (or `zhah-KARD`) | Short, crisp two syllables. |
| **entropy** | `EN-truh-pee` | Stress `EN`, glide cleanly through `truh-pee`. |
| **colinhacks/zod** | `KOL-in-haks slash ZOD` | Clear `ZOD` rhyming with "pod". |
| **Vitest** | `VEE-test` | Like "Vite" (`VEET`) + "test" — never "vye-test". |
| **taxonomy** | `tak-SON-uh-mee` | Stress `SON`. |
| **semantic AST** | `suh-MAN-tik ay-ess-tee` | Say `A-S-T` as three crisp letters. |
| **non-upstream** | `non-UP-streem` | Punch `NON` to emphasize zero memorization. |
| **deterministic** | `dee-TER-min-is-tik` | Steady, authoritative cadence. |

**Breath & Pace Check:** Speak 10% slower than normal excited speed, drop pitch slightly at the end of every **[GETHU / PUNCHLINE]**, and pause 1 full beat before switching windows.

---

## BEAT 1 · `0:00 – 0:25` (25s) — Originality & Engineering (15%)
*Hook: Why historical commit-mining is broken, and how non-upstream AST synthesis eliminates data contamination.*

- `[SCREEN: Show Slide 1 — "HarborForge — Automated Harbor v0.25.0 Coding Task Factory & Multi-Model Studio"]`

> **[CALM]** Hi judges, I'm Mohamed Yusuff, and this is **HarborForge** — our Track 1 Coding Task Factory targeting `pallets/click` release `8.5.1`. `[CURSOR -> Rest pointer gently on the HarborForge title, then sweep left-to-right across the bottom KPI ribbon]`
> Most coding benchmarks today mine old GitHub bug-fix commits — problem enna-na, frontier models already memorized those commits during pre-training, so you're measuring recall, not engineering. `[CURSOR -> Hold still on Slide 1 KPI ribbon to let the statement land]`

- `[TRANSITION: Advance to Slide 2 — "Brief about the Idea"]`

> **[BOLD / EMPHASIS]** HarborForge flips that completely: we pin a single clean release — Click `8.5.1` — and programmatically synthesize **8 brand-new, non-upstream features** verified absent from both `8.5.1` and upstream `HEAD`. `[CURSOR -> Circle the left pillar card "Zero Bug Fixes · Zero Upstream Leakage"]`
> Zero bug fixes, zero memorization. `[CURSOR -> Tap/point briefly at the pinned commit SHA inside the top blue Core Vision card]`

- `[TRANSITION: Advance to Slide 3 — "Opportunity & Unique Selling Proposition (USP)"]`

> **[CALM]** Before any task ships, our **6-vector AST scrubber** strips private helper names, commit SHAs, line numbers, and test assertions — scoring every spec **100 out of 100** so models solve it blind from requirements alone. `[CURSOR -> Trace down the right green USP card, pausing on the 6-Vector AST Anti-Leakage bullet]`
> **[GETHU / PUNCHLINE]** *If an LLM can guess the patch from git history or prompt leaks, you didn't build an eval — you built a lookup table.* `[CURSOR -> Hold completely still]` **[PAUSE 1s]**

---

## BEAT 2 · `0:25 – 1:00` (35s) — Meaningful Variation & Repeatability (20%)
*Proof: 4 orthogonal archetypes, ΔCC/coupling calibration, `k=3` zero-flakiness determinism, and Python + TypeScript generalization.*

- `[TRANSITION: Advance to Slide 4 — "Features Offered & 8 Verified Non-Upstream Feature Tasks"]`

> **[CALM]** Real variation isn't renaming a flag five times. `[CURSOR -> Point to the top of the Archetype column]`
> We engineered **4 orthogonal behavioral archetypes** — option mutual exclusion & dependencies, group command aliases & default dispatch, custom `RegexParamType` & deprecation guidance, and JSON help/runner outputs — calibrated into Easy, Medium, and Hard using real **McCabe ΔCC** and cross-file AST coupling. `[CURSOR -> Glide smoothly down the Archetype column, then slide horizontally across the Diff and ΔCC columns]`

- `[SWITCH TO: Chrome http://localhost:8000 — Top Command App Bar + Tab 1: Verification Matrix]`

> **[CALM]** Opening the live **HarborForge Console** at `localhost:8000`: right across the Top App Bar you see live status pills — `Harbor v0.25.0`, `10/10 Lint Clean`, `97.8% Mutation Kill`, `CI Passing` — alongside one-click `Export CSV/JSON`, `Dark Mode`, and `Run Pipeline` triggers. `[CURSOR -> Sweep left-to-right across the 4 Top App Bar status pills, then briefly tap toward Export CSV/JSON and Run Pipeline]`
> Here on **Tab 1 — Verification Matrix**, judges can filter all 8 tasks by search, archetype, or difficulty and inspect `PASS (0/0)` lint/leakage, `0.0 -> 1.0` rewards, and mutation kill rates in one table. `[CURSOR -> Hover briefly over the Archetype & Difficulty filter dropdowns, then sweep across the first 2 matrix rows showing 0.0 -> 1.0 and 100% MutKill]`

- `[CURSOR -> Click Tab 5: "Live Forge & Diversity"]`

> **[BOLD / EMPHASIS]** Switching to **Tab 5**, pairwise **Jaccard** distance is **0.6676** with **1.971 bits** of archetype **entropy**, and our `k=3` SHA-256 repeatability audit confirms **0.0% flakiness** and **0.0000 reward variance**. `[CURSOR -> Hover over Diversity Matrix stats (0.6676, 1.971 bits), then slide right to hover over the green "0.0000 var" badges in the Repeatability table]`
> And to prove the factory isn't hardcoded to one language, Live Forge includes repo presets (`colinhacks/zod`, `pallets/click`) and an archetype selector — clicking **Forge Task Live** runs live Gemini synthesis on TypeScript extension seams in **`colinhacks/zod@v3.24.2`** while keeping `pallets/click` as our official Track 1 suite. `[CURSOR -> Hover the preset pills & archetype dropdown -> click "Forge Task Live" -> point to the live forged result steps]`
> **[GETHU / PUNCHLINE]** *One codebase proves a benchmark; two languages with zero-variance determinism prove a factory.* `[CURSOR -> Pause on the "0.0% Flakiness" pill]` **[PAUSE 1s]**

---

## BEAT 3 · `1:00 – 2:20` (80s) — Working Implementation (25%) & Accuracy/Validation (25%)
*Core Technical Proof (~50% of video): 4-Stage Pipeline, Isolated Separate-Verifier Docker Security, Live `harbor lint`, `nop=0.0` -> `oracle=1.0`, 115 P2P regression guard, and Gate 2.5 AST Mutation Kill (`97.8%`).*

- `[SWITCH TO: PowerPoint — Slide 5 ("End-to-End 4-Stage Automated Pipeline Flow")]`

> **[CALM]** Under the hood, `generate.py` runs a 4-stage pipeline: AST synthesis, anti-leakage scrubbing, Harbor v0.25.0 packaging, and a **5-gate verification harness**. `[CURSOR -> Sweep left-to-right across Stage 1 -> Stage 2 -> Stage 3 -> Stage 4 cards]`
> Every task enforces exact SWE-bench fractional grading — **115 real Click `pass_to_pass` regression tests** act as a hard gate: break even one existing Click behavior, reward drops straight to `0.0`. `[CURSOR -> Trace across the bottom SWE-bench Fractional Reward bar]`

- `[TRANSITION: Advance to Slide 6 ("Interactive Web Observability Studio & 1-Command CLI"), pause 1s, then advance to Slide 7 ("System Architecture & Harbor v0.25.0 Security Isolation")]`

> **[BOLD / EMPHASIS]** Security isolation is strict Harbor `schema_version = 1.4`: the agent runs as non-root `agent` on a squashed 1-commit workspace with zero access to `/tests`. `[CURSOR -> Circle Container A (Agent Environment) on the left]`
> Only `/app/src/click` crosses into the isolated verifier container. `[CURSOR -> Follow the green "src/click" arrow right into Container B (Separate Harbor Verifier)]`

- `[SWITCH TO: Terminal]`

> **[BOLD / EMPHASIS]** Let's verify live: `harbor lint --select ALL` across all 17 rules reports **zero findings** on both Python and TypeScript bundles — and **11 out of 11** automated pipeline, schema, and security tests pass in under 3 seconds. `[CURSOR -> Press Enter on: .\.venv\Scripts\harbor.exe lint --select ALL tasks\click-option-mutually-exclusive-groups tasks_zod\zod-string-slug-validator ; .\.venv\Scripts\pytest.exe -q tests/ -> highlight "11 passed"]`
> In our live Harbor Docker runs, every single task hits exact **`nop = 0.0`** — all **115 of 115** existing Click regression tests pass while all **36** novel feature tests fail — and **`oracle = 1.0`** with **151 out of 151** total checks green. `[CURSOR -> Keep terminal clean, then Alt+Tab smoothly to Chrome]`

- `[SWITCH TO: Chrome http://localhost:8000 — Tab 2: Task & Diff Inspector]`

> **[BOLD / EMPHASIS]** Now here is our hardest quality bar — **Tab 2, Task & Diff Inspector**, and **Gate 2.5 semantic AST Mutation Testing**. `[CURSOR -> Click "Task & Diff Inspector" tab -> select "click-option-mutually-exclusive-groups" from the task dropdown]`
> On the left is the zero-leakage `instruction.md` with its `100/100` rubric and live `reward.txt` badges; on the right you can inspect `solve.sh`, `test_outputs.py`, `fail_to_pass.json`, `pass_to_pass.json`, `grade.py`, and `task.toml` side by side. `[CURSOR -> Gesture over the left instruction.md pane & reward strip, then sweep across the right file sub-tabs from solve.sh through task.toml]`
> Even if `nop` is `0` and `oracle` is `1`, weak tests can still let broken code slip through — so inside **Gate 2.5 Mutants**, we inject semantic AST bugs (flipping comparisons, negating conditions, returning `None`) into oracle-modified lines; across all 8 tasks, our test suites kill **44 out of 45 AST mutants — a 97.8% kill rate**. `[CURSOR -> Click "Gate 2.5 Mutants" sub-tab -> slowly move pointer down the green "KILLED" badges (6/6 KILLED)]`

- `[CURSOR -> Click Tab 3: "AST Dependency Graph"]`

> **[CALM]** On **Tab 3 — AST Dependency Graph**, you can switch between any task to inspect exact cross-file call-graph edges and confirm private helpers were scrubbed before reaching `instruction.md`. `[CURSOR -> Hover briefly on the AST task selector dropdown -> hover over a blue modified public symbol node, then a red scrubbed private helper node]`
> **[GETHU / PUNCHLINE]** *A benchmark is only as honest as its verifier — if weak patches pass, your leaderboard is noise.* `[CURSOR -> Hold still on the SVG graph]` **[PAUSE 1s]**

---

## BEAT 4 · `2:20 – 2:45` (25s) — Practical Impact, Live Multi-Model Signal & Clarity (15%)
*Proof: 16 live blind Gemini trials separating models, automated failure taxonomy, green CI, and full disclosure.*

- `[SWITCH TO: Chrome http://localhost:8000 — Tab 4: Benchmark & Failure Taxonomy]`

> **[BOLD / EMPHASIS]** Finally, on **Tab 4 — Benchmark & Failure Taxonomy**, does this actually separate real AI coding models? We ran **16 blind live Gemini trials** with zero test access. `[CURSOR -> Click Tab 4 -> hover over the top of the Pass@1 Agent Comparison Matrix]`
> The leaderboard separates cleanly: **Oracle 100%**, **`gemini-3.1-flash-lite` at 37.5% Pass@1 (`0.4562` mean fractional reward)**, **`gemini-3.5-flash-lite` at 12.5% (`0.2062` fractional)**, and **Nop at 0%** — catching real partial fixes (`0.25`, `0.40`) and real regression-gate failures automatically classified into 4 failure **taxonomy** classes, all exportable via CSV or JSON. `[CURSOR -> Trace down the 4 Pass@1 bars from Oracle to Nop -> sweep right to the Failure Taxonomy chart -> flick briefly toward Export CSV/JSON in the top bar]`

- `[SWITCH TO: PowerPoint — Slide 8 ("Technologies, Frameworks & Declared Tools") -> Slide 9 ("Implementation Cost & Live Validation Evidence") -> Slide 10 ("Deliverables Checklist")]`

> **[CALM]** All models and tools — Gemini 3.1/3.5 Flash-Lite, `codexstar69/bug-hunter`, and Antigravity — are fully disclosed in `TECHNICAL_EXPLANATION.md`, and core generation runs offline at **$0 API cost**. `[CURSOR -> Tap Slide 8 bottom disclosure box, advance to Slide 9, advance to Slide 10]`

- `[SWITCH TO: Chrome Tab B (https://github.com/Mohamed-529/HarborForge) -> final cut to Slide 11 ("Thank you")]`

> **[BOLD / EMPHASIS]** Everything is reproducible with one command and backed by **green GitHub Actions CI** on `Mohamed-529/HarborForge`. `[CURSOR -> Circle the green "HarborForge CI | passing" badge at the top of the README]`
> **[GETHU / PUNCHLINE]** *HarborForge doesn't just generate coding tasks — it mathematically proves they're uncontaminated, strict, and ready to benchmark frontier AI.* Thank you! `[TRANSITION: Final cut to Slide 11 — "Thank you"]`
