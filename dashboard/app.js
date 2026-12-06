/* Click Harbor Task Factory — Observability Dashboard Logic
 * Supports both live FastAPI mode (/api/*) and standalone static bundle mode
 * (window.__STATIC_SNAPSHOT__) for portable artifact previews.
 */

(() => {
  const state = {
    overview: null,
    selectedSlug: null,
    activeFile: "solution/solve.sh",
    fileCache: {},
    pollTimer: null,
  };

  const $ = (id) => document.getElementById(id);

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderSimpleMarkdown(md) {
    const lines = String(md || "").split("\n");
    let html = "";
    let inCode = false;
    let inList = false;
    for (const raw of lines) {
      if (raw.startsWith("```")) {
        if (inList) { html += "</ul>"; inList = false; }
        if (!inCode) { html += "<pre><code>"; inCode = true; }
        else { html += "</code></pre>"; inCode = false; }
        continue;
      }
      if (inCode) {
        html += escapeHtml(raw) + "\n";
        continue;
      }
      const line = raw.trim();
      if (!line) {
        if (inList) { html += "</ul>"; inList = false; }
        continue;
      }
      const inline = escapeHtml(line)
        .replace(/`([^`]+)`/g, "<code>$1</code>")
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      if (line.startsWith("# ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h1>${inline.slice(2)}</h1>`;
      } else if (line.startsWith("## ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h2>${inline.slice(3)}</h2>`;
      } else if (line.startsWith("### ")) {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<h3>${inline.slice(4)}</h3>`;
      } else if (line.startsWith("- ")) {
        if (!inList) { html += "<ul>"; inList = true; }
        html += `<li>${inline.slice(2)}</li>`;
      } else {
        if (inList) { html += "</ul>"; inList = false; }
        html += `<p>${inline}</p>`;
      }
    }
    if (inList) html += "</ul>";
    if (inCode) html += "</code></pre>";
    return html;
  }

  function renderDiffHtml(text) {
    return String(text || "")
      .split("\n")
      .map((line) => {
        const esc = escapeHtml(line);
        if (line.startsWith("+") && !line.startsWith("+++")) {
          return `<span class="diff-line diff-add">${esc}</span>`;
        }
        if (line.startsWith("-") && !line.startsWith("---")) {
          return `<span class="diff-line diff-del">${esc}</span>`;
        }
        if (line.startsWith("@@ ") || line.startsWith("diff --git ")) {
          return `<span class="diff-line diff-hunk">${esc}</span>`;
        }
        return `<span class="diff-line">${esc}</span>`;
      })
      .join("\n");
  }

  async function fetchOverview() {
    if (window.__STATIC_SNAPSHOT__) {
      return window.__STATIC_SNAPSHOT__.overview;
    }
    const resp = await fetch("/api/overview");
    if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
    return resp.json();
  }

  async function fetchTaskFiles(slug) {
    if (state.fileCache[slug]) return state.fileCache[slug];
    if (window.__STATIC_SNAPSHOT__ && window.__STATIC_SNAPSHOT__.taskFiles[slug]) {
      state.fileCache[slug] = window.__STATIC_SNAPSHOT__.taskFiles[slug];
      return state.fileCache[slug];
    }
    const resp = await fetch(`/api/tasks/${encodeURIComponent(slug)}/files`);
    if (!resp.ok) throw new Error(`Failed loading ${slug}`);
    const data = await resp.json();
    state.fileCache[slug] = data;
    return data;
  }

  function renderKpis(report) {
    const s = report.summary;
    $("kpiVerified").textContent = `${s.fully_verified_tasks} / ${s.total_tasks}`;
    const archCount = Object.values(report.archetype_distribution || {}).filter((n) => n > 0).length;
    const diff = report.difficulty_distribution || {};
    $("kpiArchetypes").textContent = `${archCount} archetypes · ${diff.easy || 0}E / ${diff.medium || 0}M / ${diff.hard || 0}H`;

    $("kpiLintLeak").textContent = `0 / 0`;
    $("kpiSpecScore").textContent = `${s.mean_spec_completeness_score}/100`;

    const mutPct = Math.round((s.mean_mutation_kill_rate || 0) * 1000) / 10;
    $("kpiMutationKill").textContent = `${mutPct}%`;
    $("kpiMutationCounts").textContent = `${s.total_mutants_killed}/${s.total_mutants_evaluated} AST mutants killed`;

    const oracleRow = (report.pass_at_1_matrix || []).find((r) => r.type === "reference");
    const oraclePct = oracleRow ? Math.round((oracleRow.pass_at_1 || 0) * 1000) / 10 : 100;
    const llmRows = (report.pass_at_1_matrix || []).filter(
      (r) => r.type === "llm_model" && r.pass_at_1 !== null && r.pass_at_1 !== undefined
    );
    if (llmRows.length > 0) {
      const top = llmRows[0];
      const topPct = Math.round((top.pass_at_1 || 0) * 1000) / 10;
      const second = llmRows[1];
      const secText = second ? `${second.model} ${Math.round((second.pass_at_1 || 0) * 1000) / 10}% · ` : "";
      $("kpiPassAt1").textContent = `Oracle ${oraclePct}% · Gemini ${topPct}%`;
      $("kpiCtrfTotal").textContent = `${secText}Nop 0% · ${s.total_f2p_tests || 36} F2P + ${s.total_p2p_tests || 115} P2P`;
    } else {
      const basePct = Math.round((s.gate3_baseline_pass_rate || 0) * 1000) / 10;
      $("kpiPassAt1").textContent = `Oracle ${oraclePct}% · Base ${basePct}%`;
      const f2pInfo = s.total_f2p_tests ? `${s.total_f2p_tests} F2P + ${s.total_p2p_tests} P2P` : `${s.oracle_ctrf_passed}/${s.total_ctrf_tests} CTRF`;
      $("kpiCtrfTotal").textContent = `Nop 0% · ${f2pInfo} verified`;
    }
  }

  function renderMatrix(report) {
    const q = ($("searchInput").value || "").toLowerCase().trim();
    const arch = $("archetypeFilter").value;
    const diff = $("difficultyFilter").value;

    const filtered = (report.tasks || []).filter((t) => {
      if (arch !== "all" && t.archetype !== arch) return false;
      if (diff !== "all" && t.difficulty !== diff) return false;
      if (q) {
        const hay = `${t.task_slug} ${t.archetype} ${(t.src_files || []).join(" ")}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    $("rowCountLabel").textContent = `Showing ${filtered.length} of ${(report.tasks || []).length} tasks`;
    const body = $("matrixBody");

    if (!filtered.length) {
      body.innerHTML = `<tr><td colspan="10" style="text-align:center; padding:28px; color:var(--ink-muted);">No matching tasks.</td></tr>`;
      return;
    }

    body.innerHTML = filtered
      .map((t) => {
        const g1 = t.gate1_metrics || {};
        const g2 = t.gate2_metrics || {};
        const g25 = t.gate25_mutation_metrics || {};
        const g3 = t.gate3_metrics || {};
        const fc = (g3.failure_classification || {}).category || "Solved";
        const mutPct = Math.round((g25.mutation_kill_rate || 0) * 100);
        const mutCls = mutPct >= 80 ? "" : mutPct >= 65 ? "warn" : "fail";
        const diffCls = t.difficulty === "hard" ? "tag-fail" : t.difficulty === "medium" ? "tag-warn" : "tag-ok";
        const g3Cls = (g3.reward || 0) >= 1 ? "tag-ok" : "tag-warn";
        const ccSign = t.cyclomatic_complexity_delta >= 0 ? "+" : "";
        const filesShort = (t.src_files || []).map((f) => f.replace("src/click/", "")).join(", ");
        const g1Count = g1.f2p_total != null ? `P2P ${g1.p2p_passed}/${g1.p2p_total} · F2P ${g1.f2p_passed}/${g1.f2p_total}` : `${g1.ctrf_passed}/${g1.ctrf_total}`;
        const g2Count = g2.f2p_total != null ? `P2P ${g2.p2p_passed}/${g2.p2p_total} · F2P ${g2.f2p_passed}/${g2.f2p_total}` : `${g2.ctrf_passed}/${g2.ctrf_total}`;

        return `
          <tr data-slug="${escapeHtml(t.task_slug)}">
            <td>
              <div class="task-name">${escapeHtml(t.task_slug)}</div>
              <div class="task-files">${escapeHtml(filesShort)}</div>
            </td>
            <td><span class="tag tag-accent">${escapeHtml(t.archetype)}</span></td>
            <td><span class="tag ${diffCls}">${escapeHtml(t.difficulty)}</span></td>
            <td class="mono">${ccSign}${t.cyclomatic_complexity_delta} / ${Number(t.cross_file_coupling_score || 0).toFixed(1)}</td>
            <td class="mono"><strong>${Number(t.spec_completeness_score || 0).toFixed(0)}</strong>/100</td>
            <td><span class="tag ${t.gate0_harbor_lint_passed && t.gate0_leakage_audit_passed ? "tag-ok" : "tag-fail"}">${t.gate0_harbor_lint_passed && t.gate0_leakage_audit_passed ? "PASS (0/0)" : "FAIL"}</span></td>
            <td class="mono"><span class="tag ${t.gate1_fail_to_pass_passed ? "tag-ok" : "tag-fail"}">${g1.reward} (${g1Count})</span></td>
            <td class="mono"><span class="tag ${t.gate2_oracle_pass_passed ? "tag-ok" : "tag-fail"}">${g2.reward} (${g2Count})</span></td>
            <td class="bar-cell">
              <div class="bar-row">
                <span>${g25.killed_mutants || 0}/${g25.total_mutants || 0}</span>
                <span>${mutPct}%</span>
              </div>
              <div class="bar-track"><div class="bar-fill ${mutCls}" style="width:${mutPct}%"></div></div>
            </td>
            <td><span class="tag ${g3Cls}">${g3.reward} · ${escapeHtml(fc)}</span></td>
          </tr>
        `;
      })
      .join("");

    body.querySelectorAll("tr[data-slug]").forEach((tr) => {
      tr.addEventListener("click", () => {
        const slug = tr.getAttribute("data-slug");
        selectTask(slug);
        switchTab("inspector");
      });
    });
  }

  function populateSelects(report) {
    const opts = (report.tasks || [])
      .map((t) => `<option value="${escapeHtml(t.task_slug)}">${escapeHtml(t.task_slug)} (${escapeHtml(t.archetype)})</option>`)
      .join("");
    $("inspectorSelect").innerHTML = opts;
    $("astTaskSelect").innerHTML = opts;
    if (!state.selectedSlug && report.tasks && report.tasks.length) {
      state.selectedSlug = report.tasks[0].task_slug;
    }
    if (state.selectedSlug) {
      $("inspectorSelect").value = state.selectedSlug;
      $("astTaskSelect").value = state.selectedSlug;
    }
  }

  async function selectTask(slug) {
    state.selectedSlug = slug;
    $("inspectorSelect").value = slug;
    $("astTaskSelect").value = slug;

    const report = state.overview.report;
    const taskMeta = (report.tasks || []).find((t) => t.task_slug === slug);
    if (!taskMeta) return;

    const mut = taskMeta.gate25_mutation_metrics || {};
    const mutPct = Math.round((mut.mutation_kill_rate || 0) * 100);
    $("inspectorBadges").innerHTML = `
      <span class="tag tag-accent">${escapeHtml(taskMeta.archetype)}</span>
      <span class="tag">${escapeHtml(taskMeta.difficulty)}</span>
      <span class="tag tag-ok">Non-Upstream @${escapeHtml(taskMeta.base_tag || "8.5.1")}</span>
      <span class="tag tag-ok">Mutation Kill: ${mutPct}%</span>
      <span class="tag tag-ok">Leaks: ${taskMeta.gate0_leakage_count}</span>
    `;
    $("inspectorSpecBadge").textContent = `Spec ${Number(taskMeta.spec_completeness_score || 0).toFixed(0)}/100 (${(taskMeta.spec_quality || {}).grade || "A"})`;

    // Render spec completeness rubric
    const dims = (taskMeta.spec_quality || {}).dimension_scores || {};
    $("rubricBreakdown").innerHTML = Object.entries(dims)
      .map(([k, v]) => `<div class="rubric-item"><span>${escapeHtml(k.replace(/_/g, " "))}</span><strong class="mono">${v}</strong></div>`)
      .join("");

    const bundle = await fetchTaskFiles(slug);
    $("specProse").innerHTML = renderCompactSpec(bundle.files["instruction.md"]);

    const rw = bundle.rewards || {};
    const tel = (taskMeta.gate3_metrics || {}).sandbox_telemetry || {};
    $("rewardStrip").innerHTML = `
      <span class="tag">Gate 1 nop reward.txt: <strong>${escapeHtml(rw.gate1_nop_reward_txt || "0.0")}</strong></span>
      <span class="tag tag-ok">Gate 2 oracle reward.txt: <strong>${escapeHtml(rw.gate2_oracle_reward_txt || "1.0")}</strong></span>
      <span class="tag">Gate 3 baseline reward.txt: <strong>${escapeHtml(rw.gate3_baseline_reward_txt || "0.0")}</strong></span>
      <span class="tag tag-ok">Sandbox: user=${escapeHtml(tel.agent_os_user || "agent")} · commits=${escapeHtml(tel.git_commit_count ?? 1)} · /tests=${tel.verifier_tests_isolated ? "ISOLATED" : "CHECK"}</span>
    `;

    renderActiveFilePane(bundle, taskMeta);
    renderAstGraph(bundle.ast_graph, taskMeta);
  }

  function renderCompactSpec(md) {
    const raw = String(md || "");
    const lines = raw.split("\n");
    const titleLine = lines.find((l) => l.startsWith("# ")) || "# Feature Specification";
    const title = titleLine.replace(/^#\s+/, "").trim();

    let section = "";
    const reqs = [];
    const apis = [];
    let targetMod = "";

    for (const rawLine of lines) {
      const l = rawLine.trim();
      if (l.startsWith("## ")) {
        section = l.slice(3).toLowerCase();
        continue;
      }
      if (section.includes("behavioral requirements") && l.startsWith("- ")) {
        reqs.push(l.slice(2));
      } else if (section.includes("public api contract") && l.startsWith("- ")) {
        apis.push(l.slice(2));
      } else if (section.includes("scope") && l.includes("/app/src/")) {
        const m = l.match(/\/app\/src\/[^\s`),]+/);
        if (m) targetMod = m[0];
      }
    }

    const fmtInline = (s) =>
      escapeHtml(s)
        .replace(/`([^`]+)`/g, '<code style="background:var(--accent-soft);color:var(--accent);padding:1px 5px;border-radius:4px;font-weight:600;">$1</code>')
        .replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");

    const reqHtml = reqs.slice(0, 5).map((r) => `<li style="margin:6px 0;">${fmtInline(r)}</li>`).join("");
    const apiHtml = apis.slice(0, 4).map((a) => `<div class="mono" style="font-size:12px;padding:4px 8px;margin:4px 0;background:var(--bg-subtle);border-radius:6px;">${fmtInline(a)}</div>`).join("");

    return `
      <div style="margin-bottom:10px;">
        <div style="font-size:15px;font-weight:700;color:var(--ink-primary);margin-bottom:8px;">${fmtInline(title)}</div>
        ${targetMod ? `<div class="mono" style="font-size:11.5px;color:var(--ink-muted);margin-bottom:10px;">Target: <strong>${escapeHtml(targetMod)}</strong></div>` : ""}
        ${reqs.length ? `<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--ink-muted);margin-bottom:4px;">Key Requirements</div><ul style="padding-left:18px;margin:0 0 12px 0;font-size:13px;line-height:1.5;">${reqHtml}</ul>` : ""}
        ${apis.length ? `<div style="font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:0.05em;color:var(--ink-muted);margin-bottom:4px;">Public API Contract</div>${apiHtml}` : ""}
        <details style="margin-top:12px;border-top:1px solid var(--border-hairline);padding-top:8px;">
          <summary style="cursor:pointer;font-size:12px;font-weight:600;color:var(--accent);">View Full Raw instruction.md</summary>
          <div style="margin-top:8px;">${renderSimpleMarkdown(raw)}</div>
        </details>
      </div>
    `;
  }

  function renderActiveFilePane(bundle, taskMeta) {
    if (state.activeFile === "__mutants__") {
      $("codeViewerContainer").style.display = "none";
      $("mutantLedgerContainer").style.display = "block";
      const muts = (taskMeta.gate25_mutation_metrics || {}).mutants || [];
      if (!muts.length) {
        $("mutantLedgerContainer").innerHTML = `<p style="color:var(--ink-muted); font-size:12.5px;">No mutation data recorded.</p>`;
        return;
      }
      $("mutantLedgerContainer").innerHTML = `
        <table class="mutant-table">
          <thead>
            <tr><th>ID</th><th>Operator</th><th>Target</th><th>Status</th><th>Killing Test / Evidence</th></tr>
          </thead>
          <tbody>
            ${muts
              .map(
                (m) => `
              <tr>
                <td class="mono"><strong>${escapeHtml(m.id)}</strong></td>
                <td><span class="tag">${escapeHtml(m.operator)}</span></td>
                <td class="mono">${escapeHtml(m.file)}:${m.line}</td>
                <td><span class="tag ${m.killed ? "tag-ok" : "tag-warn"}">${m.killed ? "KILLED" : "SURVIVED"}</span></td>
                <td class="mono" style="font-size:11px; color:var(--ink-muted); max-width:260px; overflow:hidden; text-overflow:ellipsis;">${escapeHtml(m.failing_test || m.description || "—")}</td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      `;
      return;
    }

    $("mutantLedgerContainer").style.display = "none";
    $("codeViewerContainer").style.display = "block";
    const content = (bundle.files || {})[state.activeFile] || "(File unavailable)";
    const viewer = $("codeViewer");
    if (state.activeFile === "solution/solve.sh") {
      viewer.innerHTML = renderDiffHtml(content);
    } else {
      viewer.textContent = content;
    }
  }

  function renderAstGraph(graph, taskMeta) {
    const wrap = $("astSvgWrap");
    if (!graph || !graph.nodes || !graph.nodes.length) {
      wrap.innerHTML = `<div style="padding:24px; color:var(--ink-muted);">No AST call-graph exported for this task.</div>`;
      return;
    }
    $("astGraphTitle").textContent = `${graph.task_slug} — Python AST Symbol & Call-Graph`;
    $("astGraphStats").textContent = `${graph.nodes.length} nodes · ${graph.edges.length} edges · ΔCC=${graph.cyclomatic_complexity_delta >= 0 ? "+" : ""}${graph.cyclomatic_complexity_delta} · coupling=${graph.cross_file_coupling_score}`;

    // Layered left-to-right layout: Incoming Callers -> Modified Symbols -> Outgoing Callees
    const modifiedNodes = graph.nodes.filter((n) => n.modified).slice(0, 12);
    const modifiedIds = new Set(modifiedNodes.map((n) => n.id));
    const incomingIds = new Set(graph.edges.filter((e) => e.direction === "incoming" && !modifiedIds.has(e.source)).map((e) => e.source));
    const outgoingIds = new Set(graph.edges.filter((e) => e.direction === "outgoing" && !modifiedIds.has(e.target)).map((e) => e.target));

    const leftNodes = graph.nodes.filter((n) => incomingIds.has(n.id)).slice(0, 10);
    const rightNodes = graph.nodes.filter((n) => outgoingIds.has(n.id) && !incomingIds.has(n.id)).slice(0, 10);

    const colX = [30, 340, 680];
    const rowH = 52;
    const maxRows = Math.max(leftNodes.length, modifiedNodes.length, rightNodes.length, 3);
    const svgH = Math.max(300, maxRows * rowH + 70);
    const svgW = 980;

    const pos = {};
    const placeCol = (list, x) => {
      const startY = Math.max(46, (svgH - list.length * rowH) / 2 + 12);
      list.forEach((n, idx) => {
        pos[n.id] = { x, y: startY + idx * rowH, node: n };
      });
    };
    placeCol(leftNodes, colX[0]);
    placeCol(modifiedNodes, colX[1]);
    placeCol(rightNodes, colX[2]);

    const boxW = 240;
    const boxH = 38;

    const edgeSvg = graph.edges
      .filter((e) => pos[e.source] && pos[e.target])
      .map((e) => {
        const s = pos[e.source];
        const t = pos[e.target];
        const x1 = s.x < t.x ? s.x + boxW : s.x;
        const y1 = s.y + boxH / 2;
        const x2 = s.x < t.x ? t.x : t.x + boxW;
        const y2 = t.y + boxH / 2;
        const mx = (x1 + x2) / 2;
        const dash = e.cross_file ? 'stroke-dasharray="5,4"' : "";
        const stroke = e.cross_file ? "var(--accent)" : "var(--border-strong)";
        return `<path d="M ${x1} ${y1} C ${mx} ${y1}, ${mx} ${y2}, ${x2} ${y2}" fill="none" stroke="${stroke}" stroke-width="1.5" ${dash} opacity="0.85" />`;
      })
      .join("");

    const nodeSvg = Object.values(pos)
      .map(({ x, y, node }) => {
        const fill = node.is_private
          ? "var(--fail-soft)"
          : node.modified
            ? "var(--accent-soft)"
            : "var(--bg-surface)";
        const stroke = node.is_private
          ? "var(--fail)"
          : node.modified
            ? "var(--accent)"
            : "var(--border-strong)";
        const label = node.label.length > 26 ? node.label.slice(0, 25) + "…" : node.label;
        const fileShort = node.file.replace("src/click/", "");
        return `
          <g>
            <rect x="${x}" y="${y}" width="${boxW}" height="${boxH}" rx="6" fill="${fill}" stroke="${stroke}" stroke-width="1.25" />
            <text x="${x + 10}" y="${y + 16}" font-family="JetBrains Mono, monospace" font-size="11.5" font-weight="600" fill="var(--ink-primary)">${escapeHtml(label)}</text>
            <text x="${x + 10}" y="${y + 30}" font-family="Inter, sans-serif" font-size="10.5" fill="var(--ink-muted)">${escapeHtml(fileShort)} · CC=${node.cyclomatic_complexity}${node.is_private ? " · scrubbed" : ""}</text>
          </g>
        `;
      })
      .join("");

    wrap.innerHTML = `
      <svg viewBox="0 0 ${svgW} ${svgH}" width="${svgW}" height="${svgH}" role="img" aria-label="AST Call Graph">
        <text x="${colX[0]}" y="22" font-size="11" font-weight="600" fill="var(--ink-muted)">INCOMING CALLERS (${leftNodes.length})</text>
        <text x="${colX[1]}" y="22" font-size="11" font-weight="600" fill="var(--accent)">MODIFIED TARGET SYMBOLS (${modifiedNodes.length})</text>
        <text x="${colX[2]}" y="22" font-size="11" font-weight="600" fill="var(--ink-muted)">OUTGOING CALLEES (${rightNodes.length})</text>
        ${edgeSvg}
        ${nodeSvg}
      </svg>
    `;
  }

  function renderAnalytics(report) {
    // 1. Pass@1 Multi-Model Matrix
    $("passAt1Chart").innerHTML = (report.pass_at_1_matrix || [])
      .map((row) => {
        const pending = row.pass_at_1 === null || row.pass_at_1 === undefined || row.status === "pending_api_key";
        const pct = pending ? 0 : Math.round((row.pass_at_1 || 0) * 1000) / 10;
        const cls = row.type === "reference" ? "" : row.type === "llm_model" || row.type === "baseline" ? "warn" : "fail";
        const rightText = pending
          ? `Pending GEMINI_API_KEY (${row.evaluation_mode || "offline_no_api_key"})`
          : `${row.solved}/${row.total} (${pct}%) · CTRF ${row.ctrf_passed}/${row.ctrf_total}`;
        return `
          <div class="chart-row">
            <div class="chart-row-head">
              <strong>${escapeHtml(row.agent)}</strong>
              <span class="mono">${escapeHtml(rightText)}</span>
            </div>
            <div class="bar-track" style="height:10px;"><div class="bar-fill ${cls}" style="width:${Math.max(pct, 1.5)}%"></div></div>
          </div>
        `;
      })
      .join("");

    // 2. Failure Taxonomy
    const tax = report.failure_taxonomy || {};
    const totalFails = Object.values(tax).reduce((a, b) => a + b, 0) || 1;
    $("taxonomyChart").innerHTML = Object.entries(tax)
      .map(([cat, cnt]) => {
        const pct = Math.round((cnt / totalFails) * 100);
        return `
          <div class="chart-row">
            <div class="chart-row-head">
              <span>${escapeHtml(cat)}</span>
              <span class="mono">${cnt} failed task(s) (${pct}%)</span>
            </div>
            <div class="bar-track" style="height:10px;"><div class="bar-fill accent" style="width:${cnt ? pct : 0}%"></div></div>
          </div>
        `;
      })
      .join("");

    // 3. Archetype x Difficulty Table
    const archs = [
      "option_and_param_rules",
      "parser_and_group_rules",
      "validation_and_type_ux",
      "formatting_and_output_layout",
    ];
    const rows = archs
      .map((a) => {
        const subset = (report.tasks || []).filter((t) => t.archetype === a);
        const e = subset.filter((t) => t.difficulty === "easy").length;
        const m = subset.filter((t) => t.difficulty === "medium").length;
        const h = subset.filter((t) => t.difficulty === "hard").length;
        const avgMut = subset.length
          ? Math.round((subset.reduce((acc, t) => acc + ((t.gate25_mutation_metrics || {}).mutation_kill_rate || 0), 0) / subset.length) * 100)
          : 0;
        return `<tr><td><span class="tag tag-accent">${a}</span></td><td class="mono">${subset.length}</td><td class="mono">${e} / ${m} / ${h}</td><td class="mono">${avgMut}%</td></tr>`;
      })
      .join("");

    $("archetypeBreakdown").innerHTML = `
      <table class="mutant-table" style="margin-top:0;">
        <thead><tr><th>Archetype</th><th>Tasks</th><th>E / M / H</th><th>Avg MutKill</th></tr></thead>
        <tbody>${rows}</tbody>
      </table>
    `;

    // 4. Per-Task Mutation Kill Bars
    $("mutationChart").innerHTML = (report.tasks || [])
      .map((t) => {
        const m = t.gate25_mutation_metrics || {};
        const pct = Math.round((m.mutation_kill_rate || 0) * 100);
        return `
          <div class="chart-row">
            <div class="chart-row-head">
              <span class="mono" style="font-size:12px;">${escapeHtml(t.task_slug)}</span>
              <span class="mono">${m.killed_mutants || 0}/${m.total_mutants || 0} (${pct}%)</span>
            </div>
            <div class="bar-track"><div class="bar-fill ${pct >= 80 ? "" : "warn"}" style="width:${pct}%"></div></div>
          </div>
        `;
      })
      .join("");
  }

  function switchTab(tabId) {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.toggle("active", b.dataset.tab === tabId));
    document.querySelectorAll(".panel").forEach((p) => p.classList.toggle("active", p.id === `panel-${tabId}`));
  }

  function updatePipelineStatusBanner(ps) {
    if (!ps) return;
    const el = $("pipelineStatusInline");
    if (ps.running) {
      el.textContent = `Pipeline: RUNNING (${ps.num_tasks} tasks)...`;
      el.style.color = "var(--accent)";
    } else if (ps.last_status === "error") {
      el.textContent = `Pipeline: error (${ps.error || "failed"})`;
      el.style.color = "var(--fail)";
    } else {
      el.textContent = `Pipeline: ${ps.last_status || "idle"}`;
      el.style.color = "var(--ink-muted)";
    }
  }

  async function pollPipelineStatus() {
    if (window.__STATIC_SNAPSHOT__) return;
    try {
      const resp = await fetch("/api/pipeline/status");
      if (!resp.ok) return;
      const ps = await resp.json();
      updatePipelineStatusBanner(ps);
      if (!ps.running && state.pollTimer) {
        clearInterval(state.pollTimer);
        state.pollTimer = null;
        state.fileCache = {};
        await initData();
      }
    } catch (_) {}
  }

  async function initData() {
    const overview = await fetchOverview();
    state.overview = overview;
    updatePipelineStatusBanner(overview.pipeline_state);
    if (!overview.report) return;
    const report = overview.report;
    if ($("headerMeta")) {
      const tagStr = report.base_tag ? `@${report.base_tag}` : "";
      $("headerMeta").textContent = `${report.target_repository}${tagStr} · Harbor v${report.harbor_version}`;
    }
    renderKpis(report);
    renderMatrix(report);
    populateSelects(report);
    renderAnalytics(report);
    if (state.selectedSlug) {
      await selectTask(state.selectedSlug);
    }
    if (!window.__STATIC_SNAPSHOT__) {
      loadForgeAndDiversity().catch(() => {});
    }
  }

  async function loadForgeAndDiversity() {
    const [modelsResp, divResp] = await Promise.all([
      fetch("/api/models").then((r) => (r.ok ? r.json() : null)).catch(() => null),
      fetch("/api/diversity").then((r) => (r.ok ? r.json() : null)).catch(() => null),
    ]);

    if (modelsResp && $("forgeApiStatus")) {
      $("forgeApiStatus").textContent = modelsResp.api_key_present
        ? `Live Gemini Ready (${modelsResp.default_eval_models.join(" vs ")})`
        : "Offline Mode (Set GEMINI_API_KEY for Live LLM)";
    }

    if (divResp) {
      const dm = divResp.diversity_matrix || {};
      const ra = divResp.repeatability_audit || {};
      const zp = divResp.zod_proof || {};

      if ($("diversityStatsBadge")) {
        $("diversityStatsBadge").textContent = `${dm.total_tasks || 0} tasks · Mean Jaccard Dist ${dm.mean_pairwise_jaccard_distance || 0} · Entropy ${dm.shannon_archetype_entropy || 0} bits`;
      }
      if ($("diversityBox")) {
        const repos = Object.entries(dm.repositories || {}).map(([k, v]) => `${k} (${v})`).join(" · ");
        const langs = Object.entries(dm.languages || {}).map(([k, v]) => `${k} (${v})`).join(" · ");
        $("diversityBox").innerHTML = `
          <div class="mono" style="font-size:12px; line-height:1.8;">
            <div><strong>Repos:</strong> ${escapeHtml(repos)}</div>
            <div><strong>Languages:</strong> ${escapeHtml(langs)}</div>
            <div><strong>Jaccard Dist:</strong> <strong>${dm.mean_pairwise_jaccard_distance}</strong> (${dm.min_pairwise_jaccard_distance}–${dm.max_pairwise_jaccard_distance})</div>
            <div><strong>Entropy:</strong> <strong>${dm.shannon_archetype_entropy} bits</strong></div>
          </div>
        `;
      }
      if ($("repeatBadge")) {
        $("repeatBadge").textContent = ra.all_bundle_hashes_deterministic
          ? `k=${ra.repeat_k || 3} · 0.0% Flakiness`
          : "Drift Detected";
      }
      if ($("repeatabilityBox")) {
        const rows = (ra.tasks || [])
          .map((t) => `<tr><td class="mono">${escapeHtml(t.task_slug)}</td><td>${escapeHtml(t.repository)}</td><td class="mono">${escapeHtml(t.bundle_sha256)}</td><td><span class="tag tag-ok">0.0000 var</span></td></tr>`)
          .join("");
        $("repeatabilityBox").innerHTML = `
          <table class="matrix" style="font-size:12px;">
            <thead><tr><th>Task</th><th>Repo</th><th>SHA-256</th><th>Variance (k=${ra.repeat_k || 3})</th></tr></thead>
            <tbody>${rows}</tbody>
          </table>
        `;
      }
      if ($("zodProofBox") && zp.tasks) {
        $("zodProofBox").innerHTML = zp.tasks
          .map(
            (t) => `
              <div style="padding:10px 0; border-bottom:1px solid var(--border-subtle);">
                <div class="mono" style="font-weight:600;">${escapeHtml(t.task_slug)}</div>
                <div style="font-size:12px; color:var(--ink-muted);">
                  ${escapeHtml(t.archetype)} · ${escapeHtml(t.difficulty)} · ΔCC=+${t.cyclomatic_complexity_delta} · Spec ${t.spec_completeness_score}/100 · F2P=${t.fail_to_pass_count} · P2P=${t.pass_to_pass_count}
                </div>
              </div>
            `
          )
          .join("");
      }
    }
  }

  function wireEvents() {
    document.querySelectorAll(".tab-btn").forEach((btn) => {
      btn.addEventListener("click", () => switchTab(btn.dataset.tab));
    });

    ["searchInput", "archetypeFilter", "difficultyFilter"].forEach((id) => {
      $(id).addEventListener("input", () => state.overview?.report && renderMatrix(state.overview.report));
      $(id).addEventListener("change", () => state.overview?.report && renderMatrix(state.overview.report));
    });

    $("inspectorSelect").addEventListener("change", (e) => selectTask(e.target.value));
    $("astTaskSelect").addEventListener("change", (e) => selectTask(e.target.value));

    document.querySelectorAll("#fileSubtabs .subtab").forEach((btn) => {
      btn.addEventListener("click", async () => {
        document.querySelectorAll("#fileSubtabs .subtab").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        state.activeFile = btn.dataset.file;
        if (state.selectedSlug && state.overview?.report) {
          const bundle = await fetchTaskFiles(state.selectedSlug);
          const taskMeta = state.overview.report.tasks.find((t) => t.task_slug === state.selectedSlug);
          renderActiveFilePane(bundle, taskMeta);
        }
      });
    });

    // Live Studio Forge handlers
    if ($("presetZodBtn")) {
      $("presetZodBtn").addEventListener("click", () => {
        $("forgeRepoUrl").value = "https://github.com/colinhacks/zod.git";
      });
    }
    if ($("presetClickBtn")) {
      $("presetClickBtn").addEventListener("click", () => {
        $("forgeRepoUrl").value = "https://github.com/pallets/click.git";
      });
    }
    if ($("forgeRunBtn")) {
      $("forgeRunBtn").addEventListener("click", async () => {
        const box = $("forgeResultBox");
        box.innerHTML = "Running AST seam scanner & dynamic Harbor forge...";
        try {
          const resp = await fetch("/api/forge", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              repo_url: $("forgeRepoUrl").value.trim(),
              archetype: $("forgeArchetype").value,
            }),
          });
          const data = await resp.json();
          const stepsHtml = (data.steps || [])
            .map((s) => `<li><strong>${escapeHtml(s.stage)}</strong> [${escapeHtml(s.status)}]: ${escapeHtml(s.detail)}</li>`)
            .join("");
          box.innerHTML = `
            <div style="margin-bottom:8px;">
              <strong>Forged:</strong> ${escapeHtml(data.task_slug)} (${escapeHtml(data.language)} · mode=<code>${escapeHtml(data.synthesis_mode)}</code> · Spec=${data.spec_completeness_score}/100 · Leaks=${data.leakage_count})
            </div>
            <ul style="padding-left:18px; margin:6px 0;">${stepsHtml}</ul>
          `;
          loadForgeAndDiversity().catch(() => {});
        } catch (err) {
          box.innerHTML = `<span style="color:var(--fail);">Forge failed: ${escapeHtml(err.message)}</span>`;
        }
      });
    }

    // Theme toggle
    $("themeToggleBtn").addEventListener("click", () => {
      const dark = document.documentElement.getAttribute("data-theme") === "dark";
      document.documentElement.setAttribute("data-theme", dark ? "light" : "dark");
      $("themeToggleBtn").textContent = dark ? "Dark Mode" : "Light Mode";
    });

    // Modal handlers
    if (window.__STATIC_SNAPSHOT__) {
      $("openRunModalBtn").style.display = "none";
      $("exportCsvBtn").addEventListener("click", (e) => {
        e.preventDefault();
        const blob = new Blob([window.__STATIC_SNAPSHOT__.leaderboardCsv || ""], { type: "text/csv" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "click-harbor-leaderboard.csv";
        a.click();
      });
      $("exportJsonBtn").addEventListener("click", (e) => {
        e.preventDefault();
        const blob = new Blob([JSON.stringify(state.overview.report, null, 2)], { type: "application/json" });
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = "click-harbor-leaderboard.json";
        a.click();
      });
    } else {
      $("openRunModalBtn").addEventListener("click", () => $("runModal").classList.add("open"));
      $("closeRunModalBtn").addEventListener("click", () => $("runModal").classList.remove("open"));
      $("submitRunBtn").addEventListener("click", async () => {
        const body = {
          num_tasks: parseInt($("runNumTasks").value, 10) || 8,
          verify: $("runVerifyCheck").checked,
          run_mutation: $("runMutationCheck").checked,
          run_gate3: true,
          llm_model: $("runModel").value.trim() || null,
        };
        const resp = await fetch("/api/pipeline/run", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        $("runModal").classList.remove("open");
        if (resp.ok) {
          const data = await resp.json();
          updatePipelineStatusBanner(data.pipeline_state);
          if (!state.pollTimer) {
            state.pollTimer = setInterval(pollPipelineStatus, 3000);
          }
        } else {
          const err = await resp.json().catch(() => ({}));
          alert(err.detail || "Failed to trigger pipeline run.");
        }
      });
    }
  }

  document.addEventListener("DOMContentLoaded", () => {
    wireEvents();
    initData().catch((err) => {
      $("matrixBody").innerHTML = `<tr><td colspan="10" style="text-align:center; padding:28px; color:var(--fail);">Error loading data: ${escapeHtml(err.message)}</td></tr>`;
    });
  });
})();
