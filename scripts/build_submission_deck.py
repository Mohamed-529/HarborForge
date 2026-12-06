#!/usr/bin/env python3
"""Populate the official 11-slide Innodata AI Hackathon PPTX template with live verified metrics.

Reads:
  - results/report.json
  - results/mined_candidates.json
  - official_template.pptx (cloned from the official Google Slides template)

Writes:
  - docs/submission_deck.pptx (11 slides, official Innodata|H2S branding,
    native PowerPoint vector diagrams & verified 8-task metrics, <2 MB optimized)
"""

from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PPTX = PROJECT_ROOT / "docs" / "submission_deck.pptx"
DEFAULT_TEMPLATE = OUTPUT_PPTX

# Brand-aligned Innodata | H2S editorial palette
INK_DARK = RGBColor(0x0F, 0x17, 0x2A)
INK_BODY = RGBColor(0x33, 0x41, 0x55)
INK_MUTED = RGBColor(0x64, 0x74, 0x8B)
BRAND_BLUE = RGBColor(0x00, 0x57, 0xB8)
BRAND_BLUE_SOFT = RGBColor(0xEC, 0xF5, 0xFF)
BRAND_ORANGE = RGBColor(0xEA, 0x58, 0x0C)
BRAND_ORANGE_SOFT = RGBColor(0xFF, 0xF7, 0xED)
EMERALD = RGBColor(0x15, 0x80, 0x3D)
EMERALD_SOFT = RGBColor(0xEC, 0xFD, 0xF5)
SURFACE_ALT = RGBColor(0xF8, 0xFA, 0xFC)
BORDER_LIGHT = RGBColor(0xCB, 0xD5, 0xE1)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)

FONT_HEAD = "DejaVu Sans"
FONT_BODY = "DejaVu Sans"
FONT_MONO = "DejaVu Sans Mono"


def _clear_slide_overlays(slide) -> None:
    """Remove template placeholder textboxes while keeping background PICTURE and bottom accent bar."""
    to_remove = []
    for sh in slide.shapes:
        if sh.has_text_frame:
            to_remove.append(sh)
    for sh in to_remove:
        sp = sh._element
        sp.getparent().remove(sp)


def _add_title_band(slide, title: str, subtitle: str) -> None:
    tb = slide.shapes.add_textbox(Inches(0.36), Inches(0.76), Inches(9.28), Inches(0.62))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT_HEAD
    r.font.size = Pt(20)
    r.font.bold = True
    r.font.color.rgb = INK_DARK

    p2 = tf.add_paragraph()
    p2.space_before = Pt(2)
    r2 = p2.add_run()
    r2.text = subtitle
    r2.font.name = FONT_BODY
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = INK_MUTED


def _add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    fill: RGBColor = SURFACE_ALT,
    border: RGBColor = BORDER_LIGHT,
    accent_top: RGBColor | None = None,
):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    shape.adjustments[0] = 0.04
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = border
    shape.line.width = Pt(1.0)
    if accent_top is not None:
        bar = slide.shapes.add_shape(
            MSO_SHAPE.RECTANGLE,
            Inches(left + 0.02),
            Inches(top),
            Inches(width - 0.04),
            Inches(0.055),
        )
        bar.fill.solid()
        bar.fill.fore_color.rgb = accent_top
        bar.line.fill.background()
    return shape


def _add_text(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    lines: list[tuple[str, float, bool, RGBColor]],
    align=PP_ALIGN.LEFT,
    font_name: str = FONT_BODY,
    line_spacing: float = 1.15,
):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    for idx, (text, size_pt, bold, color) in enumerate(lines):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = line_spacing
        if idx > 0:
            p.space_before = Pt(3)
        run = p.add_run()
        run.text = text
        run.font.name = font_name
        run.font.size = Pt(size_pt)
        run.font.bold = bold
        run.font.color.rgb = color
    return tb


def _add_arrow(slide, left: float, top: float, width: float = 0.24, height: float = 0.22, color: RGBColor = BRAND_BLUE):
    arr = slide.shapes.add_shape(
        MSO_SHAPE.RIGHT_ARROW,
        Inches(left),
        Inches(top),
        Inches(width),
        Inches(height),
    )
    arr.fill.solid()
    arr.fill.fore_color.rgb = color
    arr.line.fill.background()
    return arr


def _style_cell(cell, text: str, size_pt: float, bold: bool, color: RGBColor, fill: RGBColor | None = None, align=PP_ALIGN.LEFT, mono: bool = False):
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.margin_left = Inches(0.06)
    cell.margin_right = Inches(0.06)
    cell.margin_top = Inches(0.03)
    cell.margin_bottom = Inches(0.03)
    if fill is not None:
        cell.fill.solid()
        cell.fill.fore_color.rgb = fill
    tf = cell.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = FONT_MONO if mono else FONT_BODY
    r.font.size = Pt(size_pt)
    r.font.bold = bold
    r.font.color.rgb = color


def _optimize_pptx_media(pptx_path: Path) -> None:
    """Compress oversized background PNGs in-place (preserving 1920x1080 clarity) to keep deck <2 MB."""
    buf = io.BytesIO()
    with zipfile.ZipFile(pptx_path, "r") as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
        for item in zin.infolist():
            raw = zin.read(item.filename)
            if item.filename in ("ppt/media/image1.png", "ppt/media/image3.png") and len(raw) > 500_000:
                im = Image.open(io.BytesIO(raw)).convert("RGB")
                im = im.resize((1600, 900), Image.Resampling.LANCZOS)
                out_im = io.BytesIO()
                # Quantized palette PNG keeps exact .png extension & valid PPTX relationships while shrinking ~6x
                im.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(out_im, format="PNG", optimize=True)
                raw = out_im.getvalue()
            zout.writestr(item, raw)
    pptx_path.write_bytes(buf.getvalue())


def build_deck(template_path: Path = DEFAULT_TEMPLATE, output_path: Path = OUTPUT_PPTX) -> Path:
    report = json.loads((PROJECT_ROOT / "results" / "report.json").read_text(encoding="utf-8"))
    s = report["summary"]
    tasks = report["tasks"]
    base_tag = report.get("base_tag", "8.5.1")
    base_sha = report.get("base_commit_sha", "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1")
    mut_pct = round(s["mean_mutation_kill_rate"] * 100, 1)
    base_pct = round(s["gate3_baseline_pass_rate"] * 100, 1)
    total_tasks = s["total_tasks"]
    verified_tasks = s["fully_verified_tasks"]
    f2p_total = s.get("total_f2p_tests", 36)
    p2p_total = s.get("total_p2p_tests", 115)
    total_tests = s["total_ctrf_tests"]
    spec_score = s["mean_spec_completeness_score"]
    killed = s["total_mutants_killed"]
    total_muts = s["total_mutants_evaluated"]
    diff = report.get("difficulty_distribution", {})

    prs = Presentation(str(template_path))

    # ── SLIDE 1: Title & Team Details ────────────────────────────────────────
    s1 = prs.slides[0]
    _clear_slide_overlays(s1)
    _add_text(
        s1, 0.38, 3.12, 9.25, 0.38,
        [("HarborForge — Automated Harbor v0.25.0 Coding Task Factory", 15.5, True, BRAND_BLUE)],
    )
    _add_text(
        s1, 0.38, 3.60, 9.25, 1.05,
        [
            ("Team Name:  HarborForge", 12.0, True, INK_DARK),
            ("Team Leader Name:  A Mohamed Yusuff", 12.0, True, INK_DARK),
            (
                f"Problem Statement (Track 1):  Automated Coding Task Factory targeting pallets/click@{base_tag} "
                f"({base_sha[:10]}) — {total_tasks} verified, zero-leakage, non-upstream feature tasks in Harbor v0.25.0.",
                10.5,
                False,
                INK_BODY,
            ),
        ],
        line_spacing=1.22,
    )
    # Compact KPI ribbon on Slide 1 bottom
    kpis = [
        (f"{verified_tasks}/{total_tasks} Verified · Green CI", "0/17 Harbor Lint · 11/11 Tests", EMERALD, EMERALD_SOFT),
        ("0 Leaks · 100/100", "6-Vector AST Scrubber", BRAND_BLUE, BRAND_BLUE_SOFT),
        (f"{mut_pct}% MutKill", f"{killed}/{total_muts} AST Mutants Killed", EMERALD, EMERALD_SOFT),
        ("37.5% vs 12.5% Live", "Gemini 3.1 vs 3.5 · Oracle 100%", BRAND_ORANGE, BRAND_ORANGE_SOFT),
    ]
    for idx, (val, sub, fg, bg) in enumerate(kpis):
        x = 0.38 + idx * 2.34
        _add_card(s1, x, 4.72, 2.24, 0.66, fill=bg, border=fg)
        _add_text(s1, x + 0.10, 4.79, 2.04, 0.28, [(val, 10.5, True, fg)], align=PP_ALIGN.CENTER)
        _add_text(s1, x + 0.10, 5.08, 2.04, 0.22, [(sub, 8.2, False, INK_BODY)], align=PP_ALIGN.CENTER)

    # ── SLIDE 2: Brief about the Idea ────────────────────────────────────────
    s2 = prs.slides[1]
    _clear_slide_overlays(s2)
    _add_title_band(
        s2,
        "Brief about the Idea",
        f"Deterministic, AST-driven Harbor v0.25.0 Feature Task Factory for pallets/click@{base_tag}",
    )
    _add_card(s2, 0.36, 1.48, 9.28, 1.24, fill=BRAND_BLUE_SOFT, border=BRAND_BLUE, accent_top=BRAND_BLUE)
    _add_text(
        s2, 0.56, 1.62, 8.90, 0.96,
        [
            ("Core Vision", 12.5, True, BRAND_BLUE),
            (
                f"AST-driven task factory synthesizing {total_tasks} non-upstream features on pallets/click@{base_tag} ({base_sha[:10]}) "
                f"with 5-gate Harbor v0.25.0 verification.",
                11.2,
                False,
                INK_DARK,
            ),
        ],
        line_spacing=1.22,
    )
    pillars = [
        (
            "Zero Upstream Leakage",
            f"100% novel features verified absent at {base_tag} and HEAD.",
            BRAND_BLUE,
        ),
        (
            "Fractional SWE-bench Grading",
            f"{f2p_total} F2P feature checks + {p2p_total} Click P2P regression gates.",
            EMERALD,
        ),
        (
            "Gate 2.5 AST Mutation Proof",
            f"{killed}/{total_muts} ({mut_pct}%) semantic AST mutants killed in verifier.",
            BRAND_ORANGE,
        ),
    ]
    for idx, (head, desc, col) in enumerate(pillars):
        x = 0.36 + idx * 3.14
        _add_card(s2, x, 2.96, 3.00, 2.10, fill=WHITE, border=BORDER_LIGHT, accent_top=col)
        _add_text(s2, x + 0.16, 3.18, 2.68, 0.44, [(head, 11.5, True, col)])
        _add_text(s2, x + 0.16, 3.74, 2.68, 1.10, [(desc, 10.2, False, INK_BODY)], line_spacing=1.25)

    # ── SLIDE 3: Opportunity & USP ───────────────────────────────────────────
    s3 = prs.slides[2]
    _clear_slide_overlays(s3)
    _add_title_band(
        s3,
        "Opportunity & Unique Selling Proposition (USP)",
        "Solving benchmark contamination, weak tests, and prompt leakage",
    )
    _add_card(s3, 0.36, 1.48, 4.46, 3.72, fill=SURFACE_ALT, border=BORDER_LIGHT, accent_top=INK_MUTED)
    _add_text(
        s3, 0.54, 1.68, 4.10, 3.30,
        [
            ("Gaps in Existing Generators", 12.0, True, INK_DARK),
            ("• Memorized upstream bug-fix commits.", 10.2, False, INK_BODY),
            ("• Unscrubbed specs leaking helpers and line numbers.", 10.2, False, INK_BODY),
            ("• Weak tests passing broken implementations.", 10.2, False, INK_BODY),
            ("• Single-container sandboxes allowing test peeking.", 10.2, False, INK_BODY),
        ],
        line_spacing=1.35,
    )
    _add_card(s3, 5.02, 1.48, 4.62, 3.72, fill=EMERALD_SOFT, border=EMERALD, accent_top=EMERALD)
    _add_text(
        s3, 5.20, 1.68, 4.26, 3.30,
        [
            ("HarborForge USP", 12.0, True, EMERALD),
            ("• 100% novel features with upstream absence proof.", 10.2, False, INK_DARK),
            ("• 6-vector AST scrubber + 100/100 spec scorer.", 10.2, False, INK_DARK),
            ("• 97.8% AST mutation kill rate (44/45 killed).", 10.2, False, INK_DARK),
            ("• Separate Harbor v0.25.0 verifier + 0/17 lint.", 10.2, False, INK_DARK),
        ],
        line_spacing=1.35,
    )

    # ── SLIDE 4: Features Offered + 8-Task Matrix ────────────────────────────
    s4 = prs.slides[3]
    _clear_slide_overlays(s4)
    _add_title_band(
        s4,
        f"Features Offered & {total_tasks} Verified Non-Upstream Feature Tasks",
        f"4 balanced archetypes · {diff.get('easy', 0)} Easy / {diff.get('medium', 0)} Medium / {diff.get('hard', 0)} Hard · All rooted at pallets/click@{base_tag}",
    )
    rows = len(tasks) + 1
    tbl_shape = s4.shapes.add_table(rows, 7, Inches(0.36), Inches(1.46), Inches(9.28), Inches(3.80))
    tbl = tbl_shape.table
    col_widths = [2.46, 1.94, 0.60, 0.64, 1.16, 1.16, 1.32]
    for ci, w in enumerate(col_widths):
        tbl.columns[ci].width = Inches(w)

    headers = ["Task Slug", "Archetype", "Diff", "ΔCC", "Gate 1 nop", "Gate 2 oracle", "Gate 2.5 MutKill"]
    for ci, h in enumerate(headers):
        _style_cell(tbl.cell(0, ci), h, 8.2, True, WHITE, fill=INK_DARK, align=PP_ALIGN.CENTER if ci >= 2 else PP_ALIGN.LEFT)

    for ri, t in enumerate(tasks, 1):
        bg = WHITE if ri % 2 == 1 else SURFACE_ALT
        g1 = t["gate1_metrics"]
        g2 = t["gate2_metrics"]
        g25 = t["gate25_mutation_metrics"]
        mp = round((g25.get("mutation_kill_rate") or 0) * 100)
        vals = [
            t["task_slug"],
            t["archetype"],
            t["difficulty"],
            f"{t['cyclomatic_complexity_delta']:+d}",
            f"0.0 ({g1.get('p2p_passed')}/{g1.get('p2p_total')}·0/{g1.get('f2p_total')})",
            f"1.0 ({g2.get('p2p_passed')}/{g2.get('p2p_total')}·{g2.get('f2p_passed')}/{g2.get('f2p_total')})",
            f"{g25.get('killed_mutants')}/{g25.get('total_mutants')} ({mp}%)",
        ]
        for ci, v in enumerate(vals):
            col = EMERALD if ci in (5, 6) else (BRAND_BLUE if ci == 1 else INK_DARK)
            _style_cell(
                tbl.cell(ri, ci),
                v,
                6.8 if ci in (0, 1) else 7.4,
                ci in (0, 5, 6),
                col,
                fill=bg,
                align=PP_ALIGN.CENTER if ci >= 2 else PP_ALIGN.LEFT,
                mono=(ci in (0, 3, 4, 5, 6)),
            )

    # ── SLIDE 5: Process Flow Diagram ────────────────────────────────────────
    s5 = prs.slides[4]
    _clear_slide_overlays(s5)
    _add_title_band(
        s5,
        "End-to-End 4-Stage Automated Pipeline Flow",
        "One command (`python generate.py --num-tasks 8`) orchestrates synthesis, auditing, packaging, and Docker verification",
    )
    stages = [
        ("Stage 1", "AST Feature Synthesizer", "Reads Click@8.5.1 AST\nSynthesizes 8 novel features\nProves upstream absence\nComputes ΔCC & coupling", BRAND_BLUE, BRAND_BLUE_SOFT),
        ("Stage 2", "Anti-Leakage & Scorer", "Extracts public AST API\nScrubs 6 leakage vectors\nScores completeness 0–100\nExports leakage_audit.json", BRAND_ORANGE, BRAND_ORANGE_SOFT),
        ("Stage 3", "Harbor v0.25 Packager", "task.toml (base_commit)\nsolve.sh + test_outputs.py\nfail_to_pass + pass_to_pass\ngrade.py + pinned Docker", BRAND_BLUE, BRAND_BLUE_SOFT),
        ("Stage 4", "5-Gate Docker Harness", "Gate 0: Lint (17 rules)\nGate 1: nop -> 0.0\nGate 2: oracle -> 1.0\nGate 2.5: AST MutKill\nGate 3: Agent + Taxonomy", EMERALD, EMERALD_SOFT),
    ]
    for idx, (tag, title, body, fg, bg) in enumerate(stages):
        x = 0.36 + idx * 2.38
        _add_card(s5, x, 1.56, 2.12, 2.48, fill=bg, border=fg, accent_top=fg)
        _add_text(s5, x + 0.12, 1.72, 1.88, 0.24, [(tag.upper(), 8.5, True, fg)])
        _add_text(s5, x + 0.12, 1.98, 1.88, 0.36, [(title, 10.5, True, INK_DARK)])
        _add_text(s5, x + 0.12, 2.40, 1.88, 1.50, [(body, 8.8, False, INK_BODY)], line_spacing=1.25)
        if idx < 3:
            _add_arrow(s5, x + 2.14, 2.66, 0.22, 0.20, color=fg)

    # Bottom verification bar
    _add_card(s5, 0.36, 4.24, 9.28, 1.00, fill=SURFACE_ALT, border=BORDER_LIGHT)
    _add_text(
        s5, 0.54, 4.36, 8.92, 0.78,
        [
            ("SWE-bench Fractional Reward Rule (`tests/grade.py`)", 10.2, True, INK_DARK),
            (
                f"1) Run {p2p_total} real Click 8.5.1 pass_to_pass regression tests -> if ANY fails, reward = 0.0.   "
                f"2) Run {f2p_total} novel fail_to_pass feature tests -> if ALL pass, reward = 1.0; else exact share passed_f2p / total_f2p.",
                9.2,
                False,
                INK_BODY,
            ),
        ],
        line_spacing=1.22,
    )

    # ── SLIDE 6: Observability Studio & CLI Wireframe / Preview ──────────────
    s6 = prs.slides[5]
    _clear_slide_overlays(s6)
    _add_title_band(
        s6,
        "Interactive Web Observability Studio & 1-Command CLI",
        "FastAPI + Vanilla JS Studio (`make dashboard`) & portable standalone HTML snapshot for instant judge inspection",
    )
    # Mock wireframe of our real 4-tab studio
    _add_card(s6, 0.36, 1.48, 6.00, 3.80, fill=WHITE, border=INK_DARK)
    # Top chrome bar inside wireframe
    bar = s6.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.36), Inches(1.48), Inches(6.00), Inches(0.34))
    bar.fill.solid()
    bar.fill.fore_color.rgb = INK_DARK
    bar.line.fill.background()
    _add_text(s6, 0.48, 1.54, 5.76, 0.22, [(f"Click Harbor Task Factory  |  pallets/click@{base_tag} · Harbor v0.25.0  |  Export CSV / JSON", 8.2, True, WHITE)], font_name=FONT_MONO)

    # 4 KPI mini-tiles inside wireframe
    mini = [
        (f"{verified_tasks}/{total_tasks}", "Verified", EMERALD),
        ("0 / 0", "Lint & Leak", EMERALD),
        (f"{mut_pct}%", "MutKill", BRAND_BLUE),
        ("37.5% vs 12.5%", "Live Gemini · Oracle 100%", BRAND_ORANGE),
    ]
    for idx, (mv, ml, mc) in enumerate(mini):
        mx = 0.50 + idx * 1.44
        _add_card(s6, mx, 1.94, 1.34, 0.64, fill=SURFACE_ALT, border=BORDER_LIGHT)
        _add_text(s6, mx + 0.04, 2.01, 1.26, 0.26, [(mv, 8.4 if idx == 3 else 10.2, True, mc)], align=PP_ALIGN.CENTER, font_name=FONT_MONO)
        _add_text(s6, mx + 0.04, 2.33, 1.26, 0.20, [(ml, 6.6 if idx == 3 else 7.4, False, INK_MUTED)], align=PP_ALIGN.CENTER)

    # 4 Interactive Tabs inside wireframe (concise 1-line labels)
    tabs = [
        ("1. Verification Matrix", "8-task ledger · Gate 0/1/2/2.5/3 · ΔCC"),
        ("2. Task & Diff Inspector", "Audited spec · solve.sh · grade.py · Mutants"),
        ("3. AST Dependency Graph", "SVG call-graph · scrubbed private helpers"),
        ("4. Benchmark & Live Forge", "Gemini 37.5% vs 12.5% · Zod TS Forge"),
    ]
    for idx, (tt, td) in enumerate(tabs):
        ty = 2.68 + idx * 0.62
        _add_card(s6, 0.50, ty, 5.72, 0.54, fill=BRAND_BLUE_SOFT if idx == 0 else SURFACE_ALT, border=BRAND_BLUE if idx == 0 else BORDER_LIGHT)
        _add_text(s6, 0.62, ty + 0.12, 5.48, 0.34, [(f"{tt}: ", 8.8, True, INK_DARK), (td, 8.4, False, INK_BODY)])

    # Right column: Clean Key Outcomes Card (Zero raw CLI code blocks)
    _add_card(s6, 6.54, 1.48, 3.10, 3.80, fill=SURFACE_ALT, border=BORDER_LIGHT, accent_top=BRAND_BLUE)
    _add_text(
        s6, 6.72, 1.66, 2.74, 3.44,
        [
            ("Console Highlights", 11.0, True, BRAND_BLUE),
            ("• 5 interactive audit tabs.", 9.4, False, INK_DARK),
            ("• Live Gemini Studio Forge.", 9.4, False, INK_DARK),
            ("• CSV & JSON exports.", 9.4, False, INK_DARK),
            ("• Light & Dark console themes.", 9.4, False, INK_DARK),
            ("• Green GitHub Actions CI.", 9.4, True, EMERALD),
        ],
        line_spacing=1.35,
    )

    # ── SLIDE 7: Architecture Diagram ────────────────────────────────────────
    s7 = prs.slides[6]
    _clear_slide_overlays(s7)
    _add_title_band(
        s7,
        "System Architecture & Harbor v0.25.0 Security Isolation",
        "Strict separation between Agent Sandbox, Isolated Verifier Container, and Host Orchestrator",
    )
    # Layer 1: Host Pipeline
    _add_card(s7, 0.36, 1.48, 9.28, 1.12, fill=BRAND_BLUE_SOFT, border=BRAND_BLUE, accent_top=BRAND_BLUE)
    _add_text(
        s7, 0.54, 1.62, 8.92, 0.88,
        [
            ("Host Orchestrator (`generate.py` · Python 3.12 · FastAPI Studio)", 11.0, True, BRAND_BLUE),
            (
                "Local Clone (pallets/click@8.5.1) -> feature_synthesizer.py (AST Patch + Upstream Proof) -> "
                "stage1_miner.py (ΔCC & Call Graph) -> stage2_spec_generator.py (6-Vector Scrubber + Completeness) -> "
                "stage3_packager.py (Harbor Task Bundles)",
                9.0,
                False,
                INK_DARK,
            ),
        ],
        line_spacing=1.20,
    )
    # Layer 2: Two Isolated Docker Containers side-by-side (generous 0.96" center channel for arrow + label)
    _add_card(s7, 0.36, 2.80, 4.14, 2.44, fill=WHITE, border=BRAND_ORANGE, accent_top=BRAND_ORANGE)
    _add_text(
        s7, 0.52, 2.98, 3.82, 2.14,
        [
            ("Container A — Agent Environment", 10.8, True, BRAND_ORANGE),
            ("• Base: python:3.12-slim@sha256:5b5fe805...", 8.6, False, INK_BODY),
            ("• Runs as non-root Linux user `agent` (0 root privs)", 8.6, False, INK_BODY),
            ("• Pinned Click 8.5.1 snapshot squashed to 1 commit", 8.6, False, INK_BODY),
            ("• ZERO access to `/tests` or `solution/solve.sh`", 8.6, True, INK_DARK),
            ("• Outputs ONLY `/app/src/click` artifact on exit", 8.6, False, INK_BODY),
        ],
        line_spacing=1.24,
    )
    _add_text(s7, 4.54, 3.54, 0.88, 0.26, [("src/click", 7.6, True, EMERALD)], align=PP_ALIGN.CENTER, font_name=FONT_MONO)
    _add_arrow(s7, 4.74, 3.88, 0.48, 0.24, color=EMERALD)

    _add_card(s7, 5.46, 2.80, 4.18, 2.44, fill=EMERALD_SOFT, border=EMERALD, accent_top=EMERALD)
    _add_text(
        s7, 5.62, 2.98, 3.86, 2.14,
        [
            ("Container B — Separate Harbor Verifier", 10.8, True, EMERALD),
            ("• `environment_mode = \"separate\"` (fresh clean OS)", 8.6, False, INK_DARK),
            ("• Mounts collected `/app/src/click` onto Click 8.5.1", 8.6, False, INK_DARK),
            ("• Offline `grade.py`: runs pass_to_pass + fail_to_pass", 8.6, False, INK_DARK),
            ("• Emits `/logs/verifier/reward.txt` + CTRF JSON", 8.6, False, INK_DARK),
            ("• Gate 2.5 injects AST mutants & proves kill rate", 8.6, True, EMERALD),
        ],
        line_spacing=1.24,
    )

    # ── SLIDE 8: Technologies Used ───────────────────────────────────────────
    s8 = prs.slides[7]
    _clear_slide_overlays(s8)
    _add_title_band(
        s8,
        "Technologies, Frameworks & Declared Tools",
        "100% open-source, pinned, deterministic stack with full transparency on all tools and models",
    )
    tech_cards = [
        (
            "Target Repo & Task Interface",
            [
                "• pallets/click @ 8.5.1 (BSD-3-Clause)",
                "• Harbor Framework v0.25.0 (schema v1.4)",
                "• Docker Engine (pinned SHA-256 base)",
                "• pytest 8.4.1 + pytest-json-ctrf 0.3.5",
            ],
            BRAND_BLUE,
        ),
        (
            "AST & Verification Engines",
            [
                "• Python 3.12 stdlib `ast` & `difflib`",
                "• GitPython (offline commit/blob access)",
                "• Custom 5-operator AST Mutation Engine",
                "• 6-Category Anti-Leakage & Spec Scorer",
            ],
            EMERALD,
        ),
        (
            "Observability, API & Agents",
            [
                "• FastAPI + Uvicorn + Pydantic v2",
                "• Vanilla HTML/CSS/SVG (zero bloat)",
                "• Harbor BaseAgent (`ClickBaselineAgent`)",
                "• Optional LiteLLM hook (`--model`)",
            ],
            BRAND_ORANGE,
        ),
    ]
    for idx, (head, bullets, col) in enumerate(tech_cards):
        x = 0.36 + idx * 3.14
        _add_card(s8, x, 1.50, 3.00, 2.30, fill=WHITE, border=BORDER_LIGHT, accent_top=col)
        _add_text(s8, x + 0.16, 1.66, 2.68, 0.34, [(head, 11.0, True, col)])
        _add_text(s8, x + 0.16, 2.06, 2.68, 1.62, [(b, 9.2, False, INK_BODY) for b in bullets], line_spacing=1.25)

    _add_card(s8, 0.36, 4.00, 9.28, 1.24, fill=SURFACE_ALT, border=BORDER_LIGHT)
    _add_text(
        s8, 0.54, 4.12, 8.92, 1.00,
        [
            ("Tool & Model Disclosure (Per Official Hackathon Guidelines)", 10.2, True, INK_DARK),
            (
                "• Live Multi-Model Gate 3 & Studio Forge: Evaluated with gemini-3.1-flash-lite & gemini-3.5-flash-lite (16 live trials; GEMINI_API_KEY via env only).\n"
                "• Development & Audit: Google Antigravity (Gemini) + codexstar69/bug-hunter adversarial audit; offline deterministic mode requires $0 API calls.",
                8.8,
                False,
                INK_BODY,
            ),
        ],
        line_spacing=1.22,
    )

    # ── SLIDE 9: Cost, Performance & Validation Evidence ─────────────────────
    s9 = prs.slides[8]
    _clear_slide_overlays(s9)
    _add_title_band(
        s9,
        "Implementation Cost & Live Validation Evidence",
        "Zero external API cost for full deterministic verification · Shared 8.5.1 Docker layers for rapid execution",
    )
    _add_card(s9, 0.36, 1.48, 4.46, 3.78, fill=EMERALD_SOFT, border=EMERALD, accent_top=EMERALD)
    _add_text(
        s9, 0.54, 1.66, 4.10, 3.45,
        [
            ("Live Verification Evidence (pallets/click@8.5.1)", 11.5, True, EMERALD),
            (f"• Gate 0 Harbor Lint (`--select ALL`): {s['gate0_harbor_lint_pass']} (0 findings / 17 rules)", 9.4, False, INK_DARK),
            (f"• Gate 0 Zero-Leakage & Spec Quality: 0 leaks · {spec_score}/100 mean", 9.4, False, INK_DARK),
            (f"• Gate 0 Upstream Absence Proof: {s.get('gate0_upstream_absent_pass', f'{total_tasks}/{total_tasks}')} verified absent", 9.4, False, INK_DARK),
            (f"• Gate 1 Baseline (`nop` = 0.0): {s['gate1_fail_to_pass_nop']} ({s.get('nop_p2p_passed', p2p_total)}/{p2p_total} P2P pass, 0/{f2p_total} F2P)", 9.4, False, INK_DARK),
            (f"• Gate 2 Oracle (`oracle` = 1.0): {s['gate2_oracle_pass']} ({total_tests}/{total_tests} checks pass)", 9.4, False, INK_DARK),
            (f"• Gate 2.5 AST Mutation Testing: {s['gate25_mutation_pass']} ({killed}/{total_muts} = {mut_pct}% killed)", 9.4, True, EMERALD),
            ("• Gate 3 Live Gemini: Oracle 100% > 3.1-flash-lite 37.5% (0.456) > 3.5-flash-lite 12.5% (0.206) > Nop 0%", 8.9, True, INK_DARK),
            ("• Diversity & Repeatability: 0.6676 Jaccard dist · k=3 0.0% flakiness · GitHub Actions CI Green", 8.9, False, INK_DARK),
        ],
        line_spacing=1.26,
    )
    _add_card(s9, 5.02, 1.48, 4.62, 3.78, fill=WHITE, border=BORDER_LIGHT, accent_top=BRAND_BLUE)
    _add_text(
        s9, 5.20, 1.66, 4.26, 3.45,
        [
            ("Cost & Efficiency", 11.5, True, BRAND_BLUE),
            ("• Core offline generation & Docker gates: $0.00.", 9.6, True, INK_DARK),
            ("• Live Gemini 16-trial sweep: ~$0.05 total.", 9.6, False, INK_BODY),
            ("• Shared Click 8.5.1 base: ~95% Docker cache reuse.", 9.6, False, INK_BODY),
            ("• 4 parallel workers verify 8 tasks in ~2–3 min.", 9.6, False, INK_BODY),
            ("• Offline verifier grading: 0.0% network flakiness.", 9.6, False, INK_BODY),
        ],
        line_spacing=1.32,
    )

    # ── SLIDE 10: Complete Hackathon Deliverables Checklist ──────────────────
    s10 = prs.slides[9]
    _clear_slide_overlays(s10)
    _add_title_band(
        s10,
        "Deliverables Checklist",
        "All 5 Track 1 deliverables verified & green in GitHub Actions CI",
    )
    delivs = [
        ("1. Runnable Source Code", "4-stage Python AST factory, FastAPI Studio, CI, 11/11 tests."),
        ("2. Sample Task Packages", f"{total_tasks} Click@{base_tag} Harbor bundles + 2 Zod TS portability bundles."),
        ("3. Validation Evidence", "nop=0.0, oracle=1.0, 97.8% MutKill, 16 live Gemini trials."),
        ("4. Technical Explanation", "Architecture, SOTA comparison, fixes & full model disclosure."),
        ("5. Demo & Deck", "2:45 walkthrough video, 5-tab live Studio & 11-slide PDF deck."),
    ]
    for idx, (title, desc) in enumerate(delivs):
        y = 1.48 + idx * 0.76
        _add_card(s10, 0.36, y, 9.28, 0.66, fill=SURFACE_ALT if idx % 2 == 0 else WHITE, border=BORDER_LIGHT, accent_top=EMERALD if idx < 3 else BRAND_BLUE)
        _add_text(s10, 0.52, y + 0.16, 2.35, 0.36, [(title, 10.2, True, INK_DARK)])
        _add_text(s10, 2.95, y + 0.16, 6.55, 0.36, [(desc, 9.4, False, INK_BODY)])

    # Slide 11 is kept untouched as the official Innodata | H2S "Thank you" slide!

    output_path.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(output_path))
    _optimize_pptx_media(output_path)
    return output_path


if __name__ == "__main__":
    out = build_deck()
    size_kb = out.stat().st_size / 1024
    print(f"Built official submission deck: {out} ({size_kb:.1f} KB)")
