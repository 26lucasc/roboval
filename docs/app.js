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

  // ---------- Hero robot animation
  // A pixel robot walks along a row of blocks and gets shoved. It alternates between the two
  // real edge cases from run 3 (normal policy, leftward push at t = 3 s): the strongest push it
  // survived and the mildest push that knocked it over.
  function initRobot() {
    const canvas = $("robot-stage");
    if (!canvas || !canvas.getContext) return;
    const ctx = canvas.getContext("2d");
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const edge = D.scatter.normal.agent.filter((s) => Math.round(s.dir) === 90 && Math.abs(s.time - 3) < 1e-6);
    const fellImp = Math.min(...edge.filter((s) => s.fell).map((s) => s.impulse));
    const okImp = Math.max(...edge.filter((s) => !s.fell && s.impulse < fellImp).map((s) => s.impulse));
    const CASES = [
      { imp: isFinite(okImp) ? okImp : 27, falls: false },
      { imp: isFinite(fellImp) ? fellImp : 28.5, falls: true },
    ];

    const C = { ink: "#f0efe9", dim: "#2f2f2c", dim2: "#8a8982", orange: "#eb6834", red: "#ef6461", green: "#3fc63f", blue: "#3987e5" };
    const BODY = [
      ".....#.....",
      "...#####...",
      "...#e#e#...",
      "...#####...",
      "....###....",
      "..#######..",
      ".#.#####.#.",
      ".#.#####.#.",
      "...#####...",
      "...##.##...",
    ];
    const LEGS = [
      ["...#...#...", "...#...#...", "...#...#...", "..##...##.."],
      ["....#.#....", "...#...#...", "..#.....#..", ".##.....##."],
    ];
    const ROWS = BODY.length + 4, COLS = 11;

    let W = 0, H = 0, P = 6, blocks = [], groundY = 0, feetY = 0;
    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const r = canvas.getBoundingClientRect();
      W = r.width; H = r.height;
      canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      P = W < 520 ? 5 : 6;
      const B = 14, S = W < 520 ? 34 : 44;
      groundY = H - 30;
      feetY = groundY - B / 2 - 3;
      const n = Math.floor((W - 16) / S);
      const off = (W - (n - 1) * S) / 2;
      blocks = Array.from({ length: n }, (_, i) => ({ x: off + i * S, glow: 0, red: 0, B }));
      if (reduce) drawStatic();
    }

    // ---- state machine
    let caseIdx = 0, phase = "walk", t = 0, x = -60, frame = 0, stepT = 0, angle = 0, vel = 0, bounced = false;
    let pusherX = null, label = null, alpha = 1;
    const pushX = () => Math.round(W * (W < 520 ? 0.38 : 0.46));
    const WALK_SPEED = () => Math.max(110, W / 7.5);

    function nearestBlock(px) {
      let best = null, d = Infinity;
      for (const b of blocks) { const dd = Math.abs(b.x - px); if (dd < d) { d = dd; best = b; } }
      return best;
    }
    function step(dt) {
      t += dt;
      for (const b of blocks) { b.glow = Math.max(0, b.glow - dt * 0.7); }
      const cs = CASES[caseIdx];
      const walking = phase === "walk" || phase === "exit";
      if (walking) {
        x += WALK_SPEED() * dt;
        stepT += dt;
        if (stepT > 0.2) { stepT = 0; frame ^= 1; const b = nearestBlock(x); if (b && Math.abs(b.x - x) < 30) b.glow = 1; }
      }
      if (phase === "walk" && x >= pushX()) { x = pushX(); phase = "push"; t = 0; frame = 0; }
      else if (phase === "push") {
        // pusher flies in from the left, hits at t = 0.35 s, then retracts
        const contact = x - (COLS / 2) * P - 6;
        if (t < 0.35) pusherX = contact - 150 * (1 - t / 0.35);
        else if (t < 0.75) pusherX = contact - 150 * ((t - 0.35) / 0.4);
        else pusherX = null;
        label = { text: `PUSH ${cs.imp.toFixed(1)} N·s`, color: C.blue };
        if (t >= 0.35) { phase = "react"; t = 0; vel = cs.falls ? 1.25 : 1.1; angle = 0; bounced = false; }
      } else if (phase === "react") {
        if (pusherX !== null) { pusherX -= 380 * dt; if (pusherX < -40) pusherX = null; }
        if (cs.falls) {
          vel += 10 * Math.sin(Math.max(angle, 0.02)) * dt;
          angle += vel * dt;
          if (angle >= Math.PI / 2) {
            angle = Math.PI / 2;
            if (!bounced) { vel = -vel * 0.18; bounced = true; } else vel = 0;
          }
          if (angle >= Math.PI / 2 - 0.02 && bounced && t > 0.4) {
            const head = nearestBlock(x + (ROWS - 2) * P);
            if (head) head.red = 1;
            phase = "down"; t = 0;
          }
        } else {
          angle = 0.36 * Math.exp(-2.4 * t) * Math.sin(6.5 * t);
          if (t > 1.6) { angle = 0; phase = "recovered"; t = 0; }
        }
      } else if (phase === "recovered") {
        label = { text: "✓ RECOVERED", color: C.green };
        if (t > 0.9) { phase = "exit"; t = 0; }
      } else if (phase === "down") {
        label = { text: "✕ FELL", color: C.red };
        if (t > 1.8) alpha = Math.max(0, 1 - (t - 1.8) / 0.5);
        if (t > 2.3) reset();
      } else if (phase === "exit") {
        if (t > 0.6) label = null;
        if (x > W + 70) reset();
      }
    }
    function reset() {
      caseIdx = (caseIdx + 1) % CASES.length;
      phase = "walk"; t = 0; x = -60; angle = 0; vel = 0; alpha = 1; label = null; pusherX = null;
      for (const b of blocks) b.red = 0;
    }

    // ---- drawing
    function drawBlocks() {
      for (const b of blocks) {
        let col = C.dim;
        if (b.red) col = C.red;
        ctx.fillStyle = col;
        ctx.fillRect(b.x - b.B / 2, groundY - b.B / 2, b.B, b.B);
        if (!b.red && b.glow > 0) {
          ctx.globalAlpha = b.glow;
          ctx.fillStyle = C.orange;
          ctx.fillRect(b.x - b.B / 2, groundY - b.B / 2, b.B, b.B);
          ctx.globalAlpha = 1;
        }
      }
    }
    // Sprites are pre-rendered per leg frame so a rotated robot has no seams between pixels.
    let spriteCache = { P: 0, frames: [] };
    function sprite(legFrame) {
      if (spriteCache.P !== P) {
        spriteCache = { P, frames: [0, 1].map((lf) => {
          const c = document.createElement("canvas");
          c.width = COLS * P; c.height = ROWS * P + P;
          const g = c.getContext("2d");
          const rows = BODY.concat(LEGS[lf]);
          const bob = lf ? 0 : P;  // frame 1 (stride) sits half a pixel-row higher
          for (let r = 0; r < rows.length; r++) {
            for (let col = 0; col < COLS; col++) {
              const ch = rows[r][col];
              if (ch === ".") continue;
              g.fillStyle = ch === "e" ? C.blue : C.ink;
              const y = r * P + (r < BODY.length ? bob : P);
              g.fillRect(col * P, y, P, P);
            }
          }
          return c;
        }) };
      }
      return spriteCache.frames[legFrame];
    }
    function drawRobot(px, ang, legFrame, a) {
      const img = sprite(legFrame);
      ctx.save();
      ctx.globalAlpha = a;
      ctx.imageSmoothingEnabled = false;
      // Lift the pivot as it tips so a fallen robot rests on top of the blocks, not inside them.
      const lift = Math.max(0, Math.sin(ang)) * (img.width / 2 - 2 * P);
      ctx.translate(Math.round(px), Math.round(feetY - lift));
      ctx.rotate(ang);
      ctx.drawImage(img, -img.width / 2, -img.height);
      ctx.restore();
    }
    function drawPusher(px) {
      const y = feetY - 9 * P;
      ctx.fillStyle = C.blue;
      ctx.fillRect(px - 3 * P, y, 3 * P, 2 * P);
      ctx.globalAlpha = 0.5;
      for (let i = 1; i <= 3; i++) ctx.fillRect(px - 3 * P - i * 14, y + (i % 2 ? 2 : P), 8, 3);
      ctx.globalAlpha = 1;
    }
    function drawLabel(px) {
      if (!label) return;
      ctx.font = '700 13px "IBM Plex Mono", ui-monospace, monospace';
      ctx.fillStyle = label.color;
      ctx.textAlign = "center";
      const lx = Math.min(Math.max(px, 70), W - 70);
      ctx.fillText(label.text, lx, feetY - ROWS * P - 18);
    }
    function drawCaption() {
      ctx.font = '500 11px "IBM Plex Mono", ui-monospace, monospace';
      ctx.fillStyle = C.dim2;
      ctx.textAlign = "left";
      ctx.fillText(`normal policy · real edge from run 3: ${CASES[0].imp.toFixed(1)} N·s holds, ${CASES[1].imp.toFixed(1)} N·s falls`, 16, H - 4);
    }
    function draw() {
      ctx.clearRect(0, 0, W, H);
      drawBlocks();
      if (pusherX !== null) drawPusher(pusherX);
      drawRobot(x, angle, phase === "walk" || phase === "exit" ? frame : 0, alpha);
      drawLabel(x);
      drawCaption();
    }
    function drawStatic() {
      x = pushX(); angle = 0; frame = 0; alpha = 1; pusherX = null;
      label = { text: `${CASES[0].imp.toFixed(1)} N·s ✓ holds · ${CASES[1].imp.toFixed(1)} N·s ✕ falls`, color: C.ink };
      draw();
    }

    // ---- loop (paused when off screen)
    let last = 0, running = false, raf = 0;
    function loop() {
      const now = performance.now();
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;
      step(dt);
      draw();
      raf = requestAnimationFrame(loop);
    }
    function start() { if (!running && !reduce) { running = true; last = performance.now(); raf = requestAnimationFrame(loop); } }
    function stop() { running = false; cancelAnimationFrame(raf); }

    resize();
    if ("ResizeObserver" in window) new ResizeObserver(resize).observe(canvas); else window.addEventListener("resize", resize);
    if (reduce) { drawStatic(); return; }
    // Debug / screenshots: ?robot-t=4.2 renders the deterministic frame at t = 4.2 s.
    const tParam = new URLSearchParams(location.search).get("robot-t");
    if (tParam !== null) {
      const target = parseFloat(tParam) || 0;
      for (let k = 0; k < target * 60; k++) step(1 / 60);
      const redraw = () => draw();
      redraw(); document.fonts?.ready.then(redraw);
      return;
    }
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((es) => es.forEach((e) => (e.isIntersecting ? start() : stop()))).observe(canvas);
    } else start();
    document.fonts?.ready.then(() => { if (reduce) drawStatic(); });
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
    initRobot();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
