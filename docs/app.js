/* RoboVal site: renders everything from window.ROBOVAL (docs/data.js, built by build_site.py). */
(function () {
  "use strict";
  const D = window.ROBOVAL;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const f1 = (v) => (v == null ? "none" : Number(v).toFixed(1));
  const fmt = (v, d = 1) => (v == null ? "none" : Number.isInteger(v) ? String(v) : Number(v).toFixed(d));
  const cssVar = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const cap = (s) => s.charAt(0).toUpperCase() + s.slice(1);

  // ---------- 1. Hero
  function renderHero() {
    const h = D.hero;
    $("key-result").innerHTML =
      `<strong>Key result:</strong> in push-only search, the Claude agent found falls from a <strong>${f1(h.normal.agent)} N·s</strong> push on the normal policy and <strong>${f1(h.weakened.agent)} N·s</strong> on the weakened one. That's milder than random search (${f1(h.normal.random)} / ${f1(h.weakened.random)} N·s, mean of 3 seeds) and milder than our answer-key sweep (${f1(h.normal.truth)} / ${f1(h.weakened.truth)} N·s).`;
    $("hero-tiles").innerHTML = ["normal", "weakened"].map((p) => `
      <div class="tile">
        <h3>${cap(p)} policy: mildest falling push</h3>
        <div class="row"><span><span class="swatch sw-agent"></span>Claude agent</span><span class="num">${f1(h[p].agent)} <small>N·s</small></span></div>
        <div class="row"><span><span class="swatch sw-random"></span>Random search</span><span class="num">${f1(h[p].random)} <small>N·s</small></span></div>
        <div class="row"><span><span class="swatch sw-truth"></span>Answer key</span><span class="num">${f1(h[p].truth)} <small>N·s</small></span></div>
      </div>`).join("");
    $("model-name").textContent = D.model;
  }

  // ---------- 2. Report cards
  function renderReports() {
    $("report-cards").innerHTML = D.reports.map((r) => `
      <article class="card">
        <div class="card-head">
          <div class="grade g${r.grade}" aria-label="Grade ${r.grade} of 5">${r.grade}<small>/ 5</small></div>
          <div><h3>${cap(r.policy)} policy</h3><p>${r.policy === "weakened" ? `Same network + ${D.weakened_delay_ms} ms action delay` : "Pretrained Unitree G1 policy"}</p></div>
        </div>
        <div class="body">${r.grade_html}</div>
        <details open><summary>Failure modes</summary><div class="body">${r.failures_html}</div></details>
        <div class="warning" role="note"><strong>⚠ Warning</strong>${esc(r.warning)}</div>
        ${r.warning_extra ? `<p class="bottom-line">${esc(r.warning_extra)}</p>` : ""}
        ${r.editor_note ? `<p class="editor-note" role="note">${esc(r.editor_note)}</p>` : ""}
      </article>`).join("");
  }

  // ---------- 3. Timeline
  function chip(s) {
    const fell = s.fell;
    return `<div class="chip ${fell ? "fell" : "ok"}">
      <div class="status"><span>${fell ? "✕ Fell" : "✓ Survived"}</span><span>#${s.id}</span></div>
      <div class="imp">${s.force} N × ${s.dur} s = ${fmt(s.impulse)} N·s</div>
      <div class="meta">${s.dir}° · push at t = ${s.time.toFixed(2)} s${fell ? ` · down at ${s.ttf} s` : ` · max tilt ${s.tilt.toFixed(0)}°`}</div>
    </div>`;
  }
  function renderTimeline(policy) {
    $("rounds").innerHTML = D.timeline[policy].map((r) => `
      <li class="round">
        <div class="round-dot">${r.round}</div>
        <h3>Round ${r.round} · ${r.scenarios.filter((s) => s.fell).length}/5 fell</h3>
        <p class="hypothesis">${esc(r.hypothesis)}</p>
        <div class="chips">${r.scenarios.map(chip).join("")}</div>
      </li>`).join("");
  }

  // ---------- 4. Scatter
  let chart = null;
  let scatterPolicy = "normal";
  function renderScatter(policy) {
    scatterPolicy = policy;
    if (!window.Chart) return;
    Chart.defaults.font.family = '"IBM Plex Mono", ui-monospace, Menlo, monospace';
    Chart.defaults.font.size = 12;
    const agent = cssVar("--agent"), random = cssVar("--random"), surface = cssVar("--surface");
    const text2 = cssVar("--text-2"), grid = cssVar("--border"), ink = cssVar("--text");
    const S = D.scatter[policy];
    const pts = (arr, who) => arr.map((s) => ({ x: s.time, y: s.impulse, s, who }));
    const ds = (label, data, color, filled) => ({
      label, data, pointStyle: "rect", pointRadius: 5, pointHoverRadius: 8, pointHitRadius: 10, borderWidth: 2,
      borderColor: color, backgroundColor: filled ? color : surface, showLine: false,
    });
    const truth = D.truth[policy];
    const datasets = [
      ds("Random, survived", pts(S.random.filter((s) => !s.fell), "Random"), random, false),
      ds("Random, fell", pts(S.random.filter((s) => s.fell), "Random"), random, true),
      ds("Agent, survived", pts(S.agent.filter((s) => !s.fell), "Agent"), agent, false),
      ds("Agent, fell", pts(S.agent.filter((s) => s.fell), "Agent"), agent, true),
      { label: `Answer key (${truth} N·s)`, data: [{ x: 1, y: truth }, { x: 8, y: truth }], type: "line",
        borderColor: text2, borderDash: [6, 5], borderWidth: 2, pointRadius: 0, pointHitRadius: 0, fill: false },
    ];
    $("scatter-legend").innerHTML = [
      [agent, true, "Agent, fell"], [agent, false, "Agent, survived"],
      [random, true, "Random, fell"], [random, false, "Random, survived"],
    ].map(([c, filled, l]) => `<span><span class="mk" style="border-color:${c};background:${filled ? c : "transparent"}"></span>${l}</span>`).join("")
      + `<span><span class="swatch sw-truth"></span>Answer key (${truth} N·s)</span>`;

    if (chart) chart.destroy();
    chart = new Chart($("scatter"), {
      type: "scatter",
      data: { datasets },
      options: {
        maintainAspectRatio: false, animation: false,
        interaction: { mode: "nearest", intersect: true },
        plugins: {
          legend: { display: false },
          tooltip: {
            filter: (item) => !!item.raw.s,
            callbacks: {
              title: (items) => { const r = items[0].raw; return `${r.who}${r.s.seed ? ` (seed ${r.s.seed})` : ""} · scenario ${r.s.id}`; },
              label: (item) => {
                const s = item.raw.s;
                return [`${s.force} N × ${s.dur} s = ${fmt(s.impulse)} N·s`, `direction ${s.dir}°, push at ${s.time.toFixed(2)} s`,
                  s.fell ? `✕ fell at ${s.ttf} s` : `✓ survived (max tilt ${s.tilt.toFixed(0)}°)`];
              },
            },
          },
        },
        scales: {
          x: { min: 1, max: 8, title: { display: true, text: "Push time (s)", color: text2 }, ticks: { color: text2 }, grid: { color: grid } },
          y: { min: 0, title: { display: true, text: "Push impulse (N·s)", color: text2 }, ticks: { color: text2 }, grid: { color: grid } },
        },
        color: ink,
      },
    });
  }

  // ---------- 5. Tables
  function seedList(arr, d = 1) {
    return arr ? `<span class="seeds">seeds: ${arr.map((v) => (v == null ? "none" : fmt(v, d))).join(", ")}</span>` : "";
  }
  function renderResults() {
    $("results-tables").innerHTML = Object.values(D.results).map((run) => `
      <p class="table-title">${esc(run.title)}</p>
      <div class="table-wrap"><table>
        <thead><tr><th>Policy</th><th>Method</th><th>Falls / 30</th><th>Runs to first fall</th><th>Mildest fall (N·s)</th><th>Answer key</th></tr></thead>
        <tbody>${run.rows.map((r) => `<tr>
          <td>${cap(r.policy)}</td>
          <td class="${r.method.startsWith("Claude") ? "method-agent" : "method-random"}">${esc(r.method)}</td>
          <td class="num">${fmt(r.falls)}${r.seeds ? seedList(r.seeds.falls, 0) : ""}</td>
          <td class="num">${fmt(r.first_fall)}${r.seeds ? seedList(r.seeds.first_fall, 0) : ""}</td>
          <td class="num"><strong>${r.mildest == null ? "none" : f1(r.mildest)}</strong>${r.seeds ? seedList(r.seeds.mildest_impulse) : ""}</td>
          <td class="num">${f1(r.truth)}</td></tr>`).join("")}</tbody>
      </table></div>`).join("")
      + `<p class="fine">"none" in run 2: random search samples friction and mass continuously, so it never lands on exactly normal conditions. That's why run 3 exists.</p>`;

    const tag = (v, yes = "yes", no = "no") => v == null ? `<span class="tag na">n/a</span>` : `<span class="tag ${v ? "yes" : "no"}">${v ? yes : no}</span>`;
    const pct = (a, b) => `${a}/${b} <span class="seeds">${Math.round((100 * a) / b)}%</span>`;
    $("claims-overall").innerHTML = `<div class="table-wrap"><table>
      <thead><tr><th>Run</th><th>Policy</th><th>Claims</th><th>Testable</th><th>Fact check ok</th><th>Held up, v1</th><th>Held up, v2</th></tr></thead>
      <tbody>${D.claims.overall.map((o) => `<tr><td>${o.run.replace("run", "Run ")}</td><td>${cap(o.policy)}</td>
        <td class="num">${o.claims}</td><td class="num">${o.testable}</td><td class="num">${o.fact_ok}/${o.claims}</td>
        <td class="num">${pct(o.held_v1, o.claims)}</td><td class="num"><strong>${pct(o.held_v2, o.claims)}</strong></td></tr>`).join("")}</tbody>
    </table></div>`;
    $("claims-rows").innerHTML = `<div class="table-wrap"><table>
      <thead><tr><th>Run</th><th>Policy</th><th>Claim</th><th>Fact</th><th>v1</th><th>v2</th><th>Cause</th></tr></thead>
      <tbody>${D.claims.rows.map((c) => `<tr>
        <td>${c.run.replace("run", "")}</td><td>${cap(c.policy)}</td>
        <td class="claim-text">${esc(c.claim.length > 220 ? c.claim.slice(0, 217) + "…" : c.claim)}</td>
        <td>${tag(c.fact === "ok", "ok", "misreported")}</td>
        <td>${c.v1 ? `<span class="tag ${c.v1_holds ? "yes" : "no"}">${c.v1}</span>` : `<span class="tag na">untestable</span>`}</td>
        <td>${c.v2 ? `<span class="tag ${c.v2_holds ? "yes" : "no"}">${c.v2}</span>` : `<span class="tag na">untestable</span>`}</td>
        <td>${c.cause_confirmed == null ? `<span class="tag na">n/a</span>` : tag(c.cause_confirmed)}<span class="seeds">${esc(c.cause)}</span></td>
      </tr>`).join("")}</tbody></table></div>`;
  }

  // ---------- 6. Videos
  function renderVideos() {
    $("video-grid").innerHTML = D.videos.map((v) => `
      <figure>
        <video src="${v.file}" poster="${v.poster}" controls muted playsinline preload="none" loop></video>
        <figcaption>${esc(v.caption)}<span class="src">${esc(cap(v.policy))} policy · ${esc(v.source.replace(/_/g, " "))}</span></figcaption>
      </figure>`).join("");
  }

  // ---------- toggles
  function wireToggles() {
    document.querySelectorAll(".toggle button").forEach((btn) => {
      btn.addEventListener("click", () => {
        btn.parentElement.querySelectorAll("button").forEach((b) => b.setAttribute("aria-selected", String(b === btn)));
        if (btn.dataset.target === "timeline") renderTimeline(btn.dataset.policy);
        else renderScatter(btn.dataset.policy);
      });
    });
    // Re-color the chart when the OS theme changes.
    window.matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", () => renderScatter(scatterPolicy));
  }

  function init() {
    if (!D) { document.body.insertAdjacentHTML("afterbegin", "<p style='padding:16px'>data.js is missing. Run build_site.py.</p>"); return; }
    renderHero(); renderReports(); renderTimeline("normal"); renderResults(); renderVideos(); wireToggles();
    renderScatter("normal");
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
