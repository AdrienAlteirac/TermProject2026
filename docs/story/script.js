/* ==========================================================================
   EU storytelling — scenes, interactions, navigation, automatic mode
   No dependencies. Runs offline from file:// or any static server.
   ========================================================================== */
(() => {
  "use strict";

  const NS = "http://www.w3.org/2000/svg";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const el = (tag, attrs = {}, parent) => {
    const n = document.createElementNS(NS, tag);
    for (const k in attrs) n.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(n);
    return n;
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const stage = $("#stage");
  const scenes = $$(".scene");
  const STEPS = scenes.map((s) => +s.dataset.steps);
  const DUR = [15, 20, 25, 35, 25]; // seconds per scene → 120 s total
  const TOTAL = DUR.reduce((a, b) => a + b, 0);

  /* ---------------------------------------------------------------- stage fit */
  let scale = 1;
  function fit() {
    scale = Math.min(innerWidth / 1600, innerHeight / 900);
    stage.style.transform = `translate(-50%, -50%) scale(${scale})`;
    drawMatrix(matrixProgress);
  }
  addEventListener("resize", fit);

  /* shared tooltip (stage coordinates) */
  const tip = document.createElement("div");
  tip.className = "tooltip";
  stage.appendChild(tip);
  function showTip(e, text) {
    const r = stage.getBoundingClientRect();
    tip.textContent = text;
    tip.style.left = (e.clientX - r.left) / scale + 18 + "px";
    tip.style.top = (e.clientY - r.top) / scale - 44 + "px";
    tip.classList.add("on");
  }
  const hideTip = () => tip.classList.remove("on");

  /* ================================================================ SCENE 1 */
  const KEY = { FR: { d: 0.2 }, DE: { d: 0.55 }, IT: { d: 0.9 }, PL: { d: 1.25 } };
  function buildMap() {
    const M = window.EU_MAP;
    const ctx = $("#map-context"), eu = $("#map-eu"), links = $("#map-links"), call = $("#map-callouts");
    M.context.forEach((d) => el("path", { d }, ctx));
    const [bx, by] = M.brussels;
    $("#map-brussels").setAttribute("transform", `translate(${bx} ${by})`);
    const maxDist = Math.max(...M.eu.map((c) => Math.hypot(c.cx - bx, c.cy - by)));
    M.eu.forEach((c, i) => {
      const p = el("path", { d: c.d, class: "eu-c" + (KEY[c.iso] ? " key" : ""), "data-name": c.name }, eu);
      // start scattered outward from Brussels, then "come together"
      const dx = (c.cx - bx) * 0.55, dy = (c.cy - by) * 0.55;
      p.style.transform = `translate(${dx}px, ${dy}px)`;
      const delay = (Math.hypot(c.cx - bx, c.cy - by) / maxDist) * 0.9 + Math.random() * 0.25;
      p.style.transitionDelay = `${delay.toFixed(2)}s, ${delay.toFixed(2)}s, 0s`;
      p.addEventListener("mousemove", (e) => showTip(e, c.name));
      p.addEventListener("mouseleave", hideTip);
      // cooperation link to Brussels
      if (c.iso !== "BE") {
        const mx = (c.cx + bx) / 2, my = (c.cy + by) / 2 - Math.hypot(c.cx - bx, c.cy - by) * 0.18;
        const l = el("path", { class: "link", d: `M${c.cx},${c.cy} Q${mx},${my} ${bx},${by}` }, links);
        l.style.setProperty("--d", (i * 0.035).toFixed(2) + "s");
      }
      if (KEY[c.iso]) {
        const g = el("g", { class: "callout", transform: `translate(${c.cx} ${c.cy})` }, call);
        g.style.setProperty("--d", KEY[c.iso].d + "s");
        // government pin
        el("circle", { r: 16, class: "pin", cy: -2 }, g);
        el("path", { class: "gov", d: "M-8 6h16M-6 4v-7M0 4v-7M6 4v-7M-9 -5l9-6 9 6" }, g);
        const t = el("text", { class: "lbl", y: 40, "text-anchor": "middle" }, g);
        t.textContent = c.name;
        // three illustrative national parties
        ["#d94a4a", "#3a8bd6", "#3a9a5b"].forEach((f, k) => el("circle", { r: 6, cx: (k - 1) * 16, cy: 58, fill: f, stroke: "#fff", "stroke-width": 2 }, g));
      }
    });
    // measure link lengths for draw-on animation
    requestAnimationFrame(() => $$(".link").forEach((l) => l.style.setProperty("--len", Math.ceil(l.getTotalLength()) + 2)));
  }

  /* ================================================================ SCENE 2 */
  let docToken = 0;
  function buildOLP() {
    const seats = $("#inst-co .seats");
    for (let i = 0; i < 27; i++) {
      const a = (i / 27) * Math.PI * 2;
      el("circle", { cx: (Math.cos(a) * 58).toFixed(1), cy: (Math.sin(a) * 28).toFixed(1), r: 3.2 }, seats);
    }
    const st = $(".seal-stars");
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
      el("use", { href: "#star", width: 11, height: 11, x: (Math.cos(a) * 52 - 5.5).toFixed(1), y: (Math.sin(a) * 52 - 5.5).toFixed(1) }, st);
    }
  }
  async function runDocs() {
    const token = ++docToken;
    const docs = [$("#doc1"), $("#doc2")], paths = [$("#p-com-ep"), $("#p-com-co")];
    docs.forEach((d) => { d.style.opacity = 0; d.setAttribute("transform", "translate(330 520)"); });
    await sleep(reduced ? 0 : 1300);
    if (token !== docToken) return;
    docs.forEach((d) => (d.style.opacity = 1));
    const lens = paths.map((p) => p.getTotalLength());
    const T = reduced ? 1 : 1700;
    const t0 = performance.now();
    await new Promise((res) => {
      const tick = (now) => {
        if (token !== docToken) return res();
        const k = Math.min(1, (now - t0) / T), e = k < 0.5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
        paths.forEach((p, i) => {
          const pt = p.getPointAtLength(lens[i] * e);
          docs[i].setAttribute("transform", `translate(${pt.x} ${pt.y}) rotate(${(1 - e) * -8})`);
        });
        k < 1 ? requestAnimationFrame(tick) : res();
      };
      requestAnimationFrame(tick);
    });
    if (token !== docToken) return;
    await sleep(250);
    docs.forEach((d) => { d.style.transition = "opacity .5s"; d.style.opacity = 0; });
  }
  function stopDocs() { docToken++; $$(".doc").forEach((d) => (d.style.opacity = 0)); }

  /* ================================================================ SCENE 3 */
  // Fictional MEPs. Party → group links are real for the 2024–2029 term; people and seats are invented.
  const GROUPS = {
    LEFT: { n: "The Left", full: "The Left in the European Parliament", c: "#8e1c32" },
    SD: { n: "S&D", full: "Progressive Alliance of Socialists and Democrats", c: "#e0414f" },
    GRN: { n: "Greens/EFA", full: "The Greens/European Free Alliance", c: "#2e9e5b" },
    RE: { n: "Renew Europe", full: "Renew Europe Group", c: "#e2ac0b" },
    EPP: { n: "EPP", full: "European People's Party Group", c: "#3b8fd9" },
    ECR: { n: "ECR", full: "European Conservatives and Reformists", c: "#1d3f7a" },
  };
  const G_ORDER = ["LEFT", "SD", "GRN", "RE", "EPP", "ECR"]; // conventional left → right seating
  const COUNTRIES = { FR: "France", DE: "Germany", IT: "Italy", PL: "Poland" };
  const C_ORDER = ["FR", "DE", "IT", "PL"];
  const MEPS = [
    ["FR", "Camille", "La France insoumise", "LEFT"], ["FR", "Julien", "Parti socialiste", "SD"],
    ["FR", "Léa", "Les Écologistes", "GRN"], ["FR", "Hugo", "Renaissance", "RE"],
    ["FR", "Inès", "Renaissance", "RE"], ["FR", "Thomas", "Les Républicains", "EPP"],
    ["DE", "Anna", "Die Linke", "LEFT"], ["DE", "Lukas", "SPD", "SD"], ["DE", "Sophie", "SPD", "SD"],
    ["DE", "Felix", "Bündnis 90/Die Grünen", "GRN"], ["DE", "Marie", "FDP", "RE"],
    ["DE", "Jonas", "CDU", "EPP"], ["DE", "Lena", "CSU", "EPP"],
    ["IT", "Giulia", "Movimento 5 Stelle", "LEFT"], ["IT", "Marco", "Partito Democratico", "SD"],
    ["IT", "Chiara", "Europa Verde", "GRN"], ["IT", "Luca", "Forza Italia", "EPP"],
    ["IT", "Sara", "Fratelli d'Italia", "ECR"], ["IT", "Matteo", "Fratelli d'Italia", "ECR"],
    ["PL", "Zofia", "Nowa Lewica", "SD"], ["PL", "Jakub", "Polska 2050", "RE"],
    ["PL", "Maja", "Platforma Obywatelska", "EPP"], ["PL", "Piotr", "PSL", "EPP"],
    ["PL", "Ola", "Prawo i Sprawiedliwość", "ECR"],
  ].map(([c, name, party, g], i) => ({ i, c, name, party, g }));

  const HC = { x: 600, y: 770 }, ROWS = [[6, 235], [8, 315], [10, 395]];
  const SEATS = [];
  ROWS.forEach(([n, r]) => { for (let j = 0; j < n; j++) { const a = Math.PI - ((j + 0.5) / n) * Math.PI; SEATS.push({ a, r }); } });
  SEATS.sort((p, q) => q.a - p.a || p.r - q.r);
  SEATS.forEach((s) => { s.x = HC.x + Math.cos(s.a) * s.r; s.y = HC.y - Math.sin(s.a) * s.r; });

  let hemiMode = "country", selected = null;
  const seatEls = [];
  function hemiOrder(mode) {
    const key = mode === "country"
      ? (m) => C_ORDER.indexOf(m.c) * 100 + G_ORDER.indexOf(m.g)
      : (m) => G_ORDER.indexOf(m.g) * 100 + C_ORDER.indexOf(m.c);
    const sorted = [...MEPS].sort((a, b) => key(a) - key(b));
    const pos = {};
    sorted.forEach((m, k) => (pos[m.i] = SEATS[k]));
    return pos;
  }
  function buildHemi() {
    const seatsG = $("#hemi-seats");
    // floor arc
    el("path", { d: `M${HC.x - 450} ${HC.y + 28} H${HC.x + 450}`, stroke: "#ddd5c3", "stroke-width": 2 }, $("#hemi-labels"));
    ROWS.forEach(([, r]) => el("path", { class: "hemi-arc", d: `M${HC.x - r} ${HC.y} A${r} ${r} 0 0 1 ${HC.x + r} ${HC.y}` }, $("#hemi-labels")));
    MEPS.forEach((m) => {
      const g = el("g", { class: "seat", tabindex: 0 }, seatsG);
      el("circle", { r: 22, class: "ring", stroke: GROUPS[m.g].c }, g);
      el("circle", { r: 15.5, class: "flag", fill: `url(#flag-${m.c})` }, g);
      g.addEventListener("click", () => selectMep(m, true));
      g.addEventListener("mousemove", (e) => showTip(e, `${COUNTRIES[m.c]} · ${GROUPS[m.g].n}`));
      g.addEventListener("mouseleave", hideTip);
      seatEls[m.i] = g;
    });
    // labels for both modes
    const L = $("#hemi-labels");
    const label = (mode, id, text, color, flag) => {
      const pos = hemiOrder(mode);
      const ms = MEPS.filter((m) => (mode === "country" ? m.c : m.g) === id);
      const a = ms.reduce((s, m) => s + pos[m.i].a, 0) / ms.length;
      const r = 462, x = HC.x + Math.cos(a) * r, y = HC.y - Math.sin(a) * r;
      const g = el("g", { class: "hl " + (mode === "country" ? "cty" : "grp"), transform: `translate(${x.toFixed(1)} ${y.toFixed(1)})` }, L);
      if (flag) {
        el("circle", { r: 15, cy: -24, fill: `url(#flag-${id})`, class: "hl-flag" }, g);
        const t = el("text", { y: 16 }, g); t.textContent = text;
      } else {
        el("rect", { x: -18, y: -32, width: 36, height: 6, rx: 3, fill: color }, g);
        const t = el("text", { y: 0, fill: color }, g); t.textContent = text;
      }
    };
    C_ORDER.forEach((c) => label("country", c, COUNTRIES[c], null, true));
    G_ORDER.forEach((k) => label("group", k, GROUPS[k].n, GROUPS[k].c, false));
    el("path", { id: "hemi-linkpath" }, $("#hemi-link"));
    placeHemi("country");
    selectMep(MEPS[5], false); // Thomas, France, EPP
  }
  function placeHemi(mode) {
    hemiMode = mode;
    const pos = hemiOrder(mode);
    MEPS.forEach((m, k) => {
      const s = pos[m.i], g = seatEls[m.i];
      // small stagger so the reorganisation reads as movement, not a jump
      g.style.transitionDelay = mode === "group" ? (0.02 * k).toFixed(2) + "s" : "0s";
      g.style.transform = `translate(${s.x.toFixed(1)}px, ${s.y.toFixed(1)}px)`;
    });
    updateLink();
  }
  function updateLink() {
    if (!selected) return;
    const s = hemiOrder(hemiMode)[selected.i];
    const tx = 1128, ty = 330;
    $("#hemi-linkpath").setAttribute("d", `M${s.x + 24},${s.y} C ${s.x + 180},${s.y} ${tx - 160},${ty} ${tx},${ty}`);
  }
  function selectMep(m, flash) {
    selected = m;
    seatEls.forEach((g) => g.classList.remove("sel"));
    seatEls[m.i].classList.add("sel");
    $("#pf-flag").setAttribute("fill", `url(#flag-${m.c})`);
    $("#pf-ring").setAttribute("stroke", GROUPS[m.g].c);
    $("#pf-name").textContent = m.name;
    $("#pf-country").textContent = COUNTRIES[m.c];
    $("#pf-party").textContent = m.party;
    $("#pf-group").innerHTML = `${GROUPS[m.g].n}<small>${GROUPS[m.g].full}</small>`;
    if (flash) $$(".pf-ids .v").forEach((v) => { v.classList.remove("flash"); void v.offsetWidth; v.classList.add("flash"); });
    updateLink();
  }

  /* ================================================================ SCENE 4 */
  const VOTE_MSG = {
    for: "She follows <b>her country's delegation</b>, against her European group.",
    against: "She follows <b>her European group</b>, against most of her country.",
    abstain: "She abstains, which is <b>also a political signal</b>.",
  };
  function buildDilemma() {
    const mc = $("#mini-country");
    [-2, -1, 0, 1, 2].forEach((k, i) => {
      el("circle", { cx: k * 38, r: 14, class: "m", fill: "url(#flag-FR)", stroke: i === 4 ? "var(--against)" : "var(--for)" }, mc);
    });
    const mg = $("#mini-group");
    ["FR", "DE", "IT", "PL", "DE"].forEach((c, i) => {
      el("circle", { cx: (i - 2) * 38, r: 14, class: "m", fill: `url(#flag-${c})`, stroke: i === 2 ? "var(--for)" : "var(--against)" }, mg);
    });
    $$(".vbtn").forEach((b) => b.addEventListener("click", (e) => { castVote(b.dataset.vote); b.blur(); e.stopPropagation(); }));
  }
  function castVote(v) {
    $$(".vbtn").forEach((b) => b.classList.toggle("on", b.dataset.vote === v));
    const ring = $("#hero-ring");
    ring.setAttribute("class", "hero-ring" + (v ? " " + v : ""));
    $("#vp-result").innerHTML = v ? VOTE_MSG[v] : "Click an option";
    $(".pull-country").style.strokeWidth = v === "for" ? 9 : "";
    $(".pull-group").style.strokeWidth = v === "against" ? 9 : "";
  }

  // pattern MEPs: 2 panels × (2 countries × 2 groups × 2 MEPs)
  const PM = [];
  ["A", "B"].forEach((panel) => {
    ["FR", "DE"].forEach((c) => ["A", "B"].forEach((g) => [0, 1].forEach((k) => PM.push({ panel, c, g, k }))));
  });
  const pmEls = [];
  let patTimers = [];
  const clearPat = () => { patTimers.forEach(clearTimeout); patTimers = []; };
  const later = (ms, fn) => patTimers.push(setTimeout(fn, reduced ? 0 : ms));

  function buildPatterns() {
    const G = $("#pat-meps");
    PM.forEach((m, i) => {
      const g = el("g", { class: "pm" }, G);
      if (m.g === "A") el("circle", { r: 27, class: "vring" }, g);
      else el("rect", { x: -27, y: -27, width: 54, height: 54, rx: 7, class: "vring" }, g);
      if (m.g === "A") el("circle", { r: 18, class: "flag", fill: `url(#flag-${m.c})` }, g);
      else el("rect", { x: -18, y: -18, width: 36, height: 36, rx: 4, class: "flag", fill: `url(#flag-${m.c})` }, g);
      m.el = g; pmEls.push(g);
      g.addEventListener("mousemove", (e) => showTip(e, `${COUNTRIES[m.c]} · Group ${m.g}`));
      g.addEventListener("mouseleave", hideTip);
    });
  }
  function grid(list, cx, cy, cols) {
    const gap = 84, rows = Math.ceil(list.length / cols);
    list.forEach((m, i) => {
      const r = Math.floor(i / cols), c = i % cols;
      const n = Math.min(cols, list.length - r * cols);
      m.x = cx + (c - (n - 1) / 2) * gap; m.y = cy + (r - (rows - 1) / 2) * gap;
    });
  }
  function renderPM(opts = {}) {
    PM.forEach((m) => {
      m.el.style.transitionDelay = opts.stagger ? (Math.random() * 0.25).toFixed(2) + "s" : "0s";
      m.el.style.transform = `translate(${m.x}px, ${m.y}px)`;
      m.el.style.opacity = m.hidden ? 0 : 1;
      m.el.style.transition = "transform 1.1s cubic-bezier(.22,.8,.2,1), opacity .5s ease";
      const ring = m.el.querySelector(".vring");
      ring.setAttribute("class", "vring" + (m.vote ? " " + m.vote : ""));
    });
    drawLinks();
  }
  function drawLinks() {
    const L = $("#pat-links");
    L.innerHTML = "";
    const vis = PM.filter((m) => !m.hidden && m.vote && m.clustered);
    for (let i = 0; i < vis.length; i++) for (let j = i + 1; j < vis.length; j++) {
      const a = vis[i], b = vis[j];
      if (a.vote !== b.vote || a.panel !== b.panel) continue;
      const l = el("line", { x1: a.x, y1: a.y, x2: b.x, y2: b.y, class: "plink " + a.vote }, L);
      requestAnimationFrame(() => requestAnimationFrame(() => l.classList.add("on")));
    }
  }
  function patternsStep1() {
    clearPat();
    // start: lined up by panel, no vote yet
    ["A", "B"].forEach((p) => {
      const list = PM.filter((m) => m.panel === p);
      const cx = p === "A" ? 420 : 1180;
      list.forEach((m, i) => { m.x = cx + (i - 3.5) * 82; m.y = 470; m.vote = null; m.hidden = false; m.clustered = false; });
    });
    renderPM();
    later(700, () => {
      PM.forEach((m) => {
        m.vote = m.panel === "A" ? (m.g === "A" ? "for" : "against") : (m.c === "FR" ? "for" : "against");
      });
      renderPM();
    });
    later(1500, () => {
      ["A", "B"].forEach((p) => {
        const base = p === "A" ? [270, 570] : [1030, 1330];
        const f = PM.filter((m) => m.panel === p && m.vote === "for");
        const a = PM.filter((m) => m.panel === p && m.vote === "against");
        // within a cluster, sort so that the shared trait is obvious
        const sortKey = (m) => (m.c + m.g);
        grid(f.sort((x, y) => sortKey(x).localeCompare(sortKey(y))), base[0], 590, 2);
        grid(a.sort((x, y) => sortKey(x).localeCompare(sortKey(y))), base[1], 590, 2);
        PM.forEach((m) => (m.clustered = true));
      });
      renderPM({ stagger: true });
    });
  }
  function patternsStep2() {
    clearPat();
    // keep pattern-A MEPs, move them to a single central stage; hide pattern-B MEPs
    PM.forEach((m) => { if (m.panel === "B") { m.hidden = true; m.clustered = false; } });
    const A = PM.filter((m) => m.panel === "A");
    A.forEach((m) => { m.hidden = false; m.clustered = true; m.vote = m.g === "A" ? "for" : "against"; });
    const place = () => {
      const f = A.filter((m) => m.vote === "for").sort((x, y) => (x.g + x.c).localeCompare(y.g + y.c));
      const a = A.filter((m) => m.vote === "against").sort((x, y) => (x.g + x.c).localeCompare(y.g + y.c));
      grid(f, 620, 580, f.length > 4 ? 3 : 2);
      grid(a, 1120, 580, 2);
    };
    place();
    renderPM({ stagger: true });
    // hypothetical: the crisis hits France harder → French Group-B MEPs switch side
    later(2200, () => {
      A.forEach((m) => { if (m.c === "FR" && m.g === "B") m.vote = "for"; });
      place();
      renderPM({ stagger: true });
    });
  }

  /* ================================================================ SCENE 5 */
  let matrixProgress = 0, matrixData = null, matrixRAF = 0;
  const MX = { cols: 68, rows: 40, cell: 10, gap: 1.2 };
  function genMatrix() {
    // illustrative structure: MEP blocks with shared tendencies, plus noise and absences
    let seed = 7;
    const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
    const blocks = [7, 9, 6, 8, 5, 5];
    const rowBlock = [];
    blocks.forEach((n, b) => { for (let i = 0; i < n; i++) rowBlock.push(b); });
    const data = [];
    for (let c = 0; c < MX.cols; c++) {
      // each vote splits the (illustrative) blocks along a left–right line, sometimes with a broad majority
      const cut = rnd() * 7 - 0.5, flip = rnd() < 0.5;
      const pFor = blocks.map((_, b) => ((b < cut) !== flip ? 0.93 : 0.07));
      const col = [];
      for (let r = 0; r < MX.rows; r++) {
        const x = rnd();
        if (x < 0.05) col.push(3);            // absent / did not vote
        else if (x < 0.08) col.push(2);       // abstain
        else col.push(rnd() < pFor[rowBlock[r]] ? 0 : 1);
      }
      data.push(col);
    }
    return data;
  }
  function drawMatrix(p) {
    const cv = $("#matrix");
    if (!cv || !matrixData) return;
    const k = Math.max(1, (window.devicePixelRatio || 1) * scale);
    const W = 760, H = 460;
    if (cv.width !== Math.round(W * k)) { cv.width = Math.round(W * k); cv.height = Math.round(H * k); }
    const ctx = cv.getContext("2d");
    ctx.setTransform(k, 0, 0, k, 0, 0);
    ctx.clearRect(0, 0, W, H);
    const cw = W / MX.cols, ch = H / MX.rows;
    const shown = Math.floor(p * MX.cols);
    const colors = ["#138a72", "#d2552d", "#9a9a9a", "#ebe4d3"];
    for (let c = 0; c < MX.cols; c++) for (let r = 0; r < MX.rows; r++) {
      ctx.fillStyle = c < shown ? colors[matrixData[c][r]] : "#efe9dc";
      ctx.fillRect(c * cw + MX.gap / 2, r * ch + MX.gap / 2, cw - MX.gap, ch - MX.gap);
    }
  }
  function runMatrix() {
    cancelAnimationFrame(matrixRAF);
    const t0 = performance.now(), T = reduced ? 1 : 2200, D = reduced ? 0 : 500;
    const tick = (now) => {
      matrixProgress = Math.max(0, Math.min(1, (now - t0 - D) / T));
      drawMatrix(matrixProgress);
      if (matrixProgress < 1) matrixRAF = requestAnimationFrame(tick);
    };
    matrixRAF = requestAnimationFrame(tick);
  }
  function runCounters() {
    $$("#scene5 [data-count]").forEach((n) => {
      const target = +n.dataset.count, dec = +(n.dataset.dec || 0), t0 = performance.now(), T = reduced ? 1 : 1500;
      const tick = (now) => {
        const k = Math.min(1, (now - t0) / T), e = 1 - Math.pow(1 - k, 3);
        n.textContent = (target * e).toLocaleString("en-US", { minimumFractionDigits: dec, maximumFractionDigits: dec });
        if (k < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    });
  }
  function buildScene5() {
    matrixData = genMatrix();
    // rail nodes above the 4 columns
    const rn = $("#rail-nodes"), xs = [245, 615, 985, 1355];
    $(".rail").setAttribute("d", `M${xs[0]} 60 H${xs[3]}`);
    xs.forEach((x, i) => {
      const g = el("g", { class: "rnode", transform: `translate(${x} 60)` }, rn);
      g.style.setProperty("--i", i);
      el("circle", { r: 24 }, g);
      const t = el("text", {}, g); t.textContent = "Q" + (i + 1);
    });
    // Q1 — loyalty: one MEP, three possible affiliations
    const q1 = $("#qv1");
    const tgt = [[45, 50, "Group", "#3b8fd9"], [140, 40, "Country", "#003399"], [235, 50, "Nat. party", "#c9a227"]];
    tgt.forEach(([x, y, , c], i) => {
      const l = el("line", { x1: 140, y1: 140, x2: x, y2: y, class: "qv-line draw" }, q1);
      l.style.setProperty("--len", 140); l.style.setProperty("--i", 0);
      l.style.stroke = c;
    });
    tgt.forEach(([x, y, t, c]) => {
      el("circle", { cx: x, cy: y, r: 16, class: "qv-node", stroke: c }, q1);
      const tx = el("text", { x, y: y - 24, class: "qv-t" }, q1); tx.textContent = t;
    });
    el("circle", { cx: 140, cy: 140, r: 20, fill: "url(#flag-FR)", stroke: "#003399", "stroke-width": 3 }, q1);
    const qm = el("text", { x: 176, y: 112, class: "qv-t", "font-size": 26, fill: "#a8851a" }, q1); qm.textContent = "?";
    // Q2 — alliances: dots settle into clusters (illustrative)
    const q2 = $("#qv2");
    el("line", { x1: 20, y1: 150, x2: 270, y2: 150, class: "qv-axis" }, q2);
    el("line", { x1: 20, y1: 150, x2: 20, y2: 10, class: "qv-axis" }, q2);
    const ax1 = el("text", { x: 258, y: 166, class: "qv-yr" }, q2); ax1.textContent = "PC1";
    const ax2 = el("text", { x: 34, y: 14, class: "qv-yr" }, q2); ax2.textContent = "PC2";
    const centers = [[75, 105, "#3b8fd9"], [160, 50, "#e0414f"], [225, 115, "#2e9e5b"]];
    let s = 3; const rnd = () => ((s = (s * 16807) % 2147483647) / 2147483647);
    centers.forEach(([cx, cy, c]) => el("circle", { cx, cy, r: 34, class: "qv-hull", stroke: c }, q2));
    for (let i = 0; i < 33; i++) {
      const [cx, cy, c] = centers[i % 3];
      const d = el("circle", { r: 4.5, fill: c, class: "qv-dot" }, q2);
      const fx = 30 + rnd() * 230, fy = 20 + rnd() * 120;
      const tx = cx + (rnd() - 0.5) * 44, ty = cy + (rnd() - 0.5) * 40;
      d.dataset.from = `${fx},${fy}`; d.dataset.to = `${tx},${ty}`;
      d.style.transform = `translate(${fx}px, ${fy}px)`;
    }
    // Q3 — change: 2019–2026 timeline with real context events (no effect implied)
    const q3 = $("#qv3");
    const X = (yr) => 18 + ((yr - 2019.5) / (2026.9 - 2019.5)) * 244;
    const axis = el("line", { x1: 18, y1: 120, x2: 262, y2: 120, class: "qv-axis draw" }, q3);
    axis.style.setProperty("--len", 250); axis.style.setProperty("--i", 2);
    [2020, 2022, 2024, 2026].forEach((y) => { const t = el("text", { x: X(y), y: 142, class: "qv-yr" }, q3); t.textContent = y; el("line", { x1: X(y), x2: X(y), y1: 116, y2: 124, class: "qv-axis" }, q3); });
    // term boundary (July 2024)
    el("line", { x1: X(2024.5), x2: X(2024.5), y1: 40, y2: 120, stroke: "#ddd5c3", "stroke-dasharray": "3 4", "stroke-width": 2 }, q3);
    const tb = el("text", { x: X(2024.5) + 4, y: 165, class: "qv-yr", "text-anchor": "start" }, q3); tb.textContent = "";
    [[2020.2, "COVID-19", 60], [2022.15, "War in Ukraine", 30], [2024.27, "Migration Pact", 60]].forEach(([y, t, ty]) => {
      el("line", { x1: X(y), x2: X(y), y1: ty + 8, y2: 120, class: "qv-ev" }, q3);
      el("circle", { cx: X(y), cy: ty + 8, r: 5, fill: "#c9a227" }, q3);
      const tx = el("text", { x: X(y), y: ty - 4, class: "qv-evt" }, q3); tx.textContent = t;
    });
    const t9 = el("text", { x: X(2022), y: 160, class: "qv-yr" }, q3); t9.textContent = "9th term";
    const t10 = el("text", { x: X(2025.7), y: 160, class: "qv-yr" }, q3); t10.textContent = "10th term";
    // Q4 — prediction: past votes → forecast
    const q4 = $("#qv4");
    const hist = [0, 0, 1, 0, 0, 1, 0, 0, 0, 1];
    hist.forEach((v, i) => el("rect", { x: 10 + i * 18, y: 70, width: 14, height: 30, rx: 3, fill: v ? "#d2552d" : "#138a72", opacity: 0.35 + i * 0.065 }, q4));
    const pred = el("path", { d: "M192 85 H228", class: "qv-pred", "marker-end": "url(#arrow-gold)" }, q4);
    el("circle", { cx: 252, cy: 85, r: 20, fill: "#fff", stroke: "#003399", "stroke-width": 3 }, q4);
    const pq = el("text", { x: 252, y: 93, class: "qv-t", "font-size": 22, fill: "#003399" }, q4); pq.textContent = "?";
    const pl = el("text", { x: 100, y: 128, class: "qv-yr" }, q4); pl.textContent = "past votes";
    const pn = el("text", { x: 252, y: 128, class: "qv-yr" }, q4); pn.textContent = "next vote";
    // finale stars ring
    const ring = $("#stars-ring");
    for (let i = 0; i < 12; i++) {
      const a = (i / 12) * Math.PI * 2 - Math.PI / 2;
      el("use", { href: "#star", width: 14, height: 14, x: (Math.cos(a) * 80 - 7).toFixed(2), y: (Math.sin(a) * 80 - 7).toFixed(2) }, ring);
    }
  }
  function clusterQ2(on) {
    $$("#qv2 .qv-dot").forEach((d, i) => {
      const [x, y] = (on ? d.dataset.to : d.dataset.from).split(",");
      d.style.transitionDelay = on ? (1.2 + i * 0.015).toFixed(2) + "s" : "0s";
      d.style.transform = `translate(${x}px, ${y}px)`;
    });
  }

  /* ================================================================ NAVIGATION */
  let cur = { scene: -1, step: 0 };

  function sceneEnter(si, step, prev) {
    const fresh = prev.scene !== si;
    if (si === 1) { if (step === 0 && (fresh || prev.step > 0)) runDocs(); if (step > 0) stopDocs(); }
    else stopDocs();
    if (si === 2) {
      placeHemi(step >= 1 ? "group" : "country");
    }
    if (si === 3) {
      if (step === 0) { clearPat(); if (fresh) castVote(null); }
      if (step === 1) patternsStep1();
      if (step === 2) patternsStep2();
      if (step === 3) clearPat();
    } else clearPat();
    if (si === 4) {
      if (step === 0 && (fresh || prev.step !== 0)) { runCounters(); runMatrix(); }
      clusterQ2(step >= 1);
    }
  }

  function go(scene, step, { fromAuto = false } = {}) {
    scene = Math.max(0, Math.min(scenes.length - 1, scene));
    step = Math.max(0, Math.min(STEPS[scene] - 1, step));
    if (scene === cur.scene && step === cur.step) return;
    if (!fromAuto && auto.on) stopAuto();
    const prev = { ...cur };
    scenes.forEach((s, i) => {
      const was = s.classList.contains("active");
      s.classList.remove("leave", "leave-back");
      if (i === scene) {
        s.classList.add("active");
        for (let k = 0; k < STEPS[i]; k++) s.classList.toggle("s" + k, k <= step);
      } else {
        if (was) {
          s.classList.add(scene > i ? "leave" : "leave-back");
          setTimeout(() => s.classList.remove("leave", "leave-back"), 1100);
        }
        s.classList.remove("active");
        // leaving a scene resets its build steps so it replays next time
        setTimeout(() => { if (!s.classList.contains("active")) for (let k = 0; k < STEPS[i]; k++) s.classList.remove("s" + k); }, 950);
      }
    });
    cur = { scene, step };
    hideTip();
    sceneEnter(scene, step, prev);
    document.body.classList.toggle("dark-scene", (scene === 3 && step === 3) || (scene === 4 && step === 2));
    $("#counter").textContent = `${scene + 1} / ${scenes.length}`;
    if (!auto.on) renderProgress();
    history.replaceState(null, "", `#${scene + 1}.${step + 1}`);
  }
  const next = () => (cur.step < STEPS[cur.scene] - 1 ? go(cur.scene, cur.step + 1) : cur.scene < scenes.length - 1 && go(cur.scene + 1, 0));
  const prev = () => (cur.step > 0 ? go(cur.scene, cur.step - 1) : cur.scene > 0 && go(cur.scene - 1, STEPS[cur.scene - 1] - 1));
  const restart = () => { stopAuto(); go(0, 0); if (cur.scene === 0) { /* replay scene 1 */ const s = scenes[0]; s.classList.remove("active", "s0", "s1"); void s.offsetWidth; cur = { scene: -1, step: 0 }; go(0, 0); } };

  /* progress */
  const prog = $("#progress");
  DUR.forEach((d) => { const s = document.createElement("div"); s.className = "seg"; s.style.flex = d; s.appendChild(document.createElement("i")); prog.appendChild(s); });
  const segs = $$(".seg", prog);
  function renderProgress(elapsed) {
    segs.forEach((s, i) => {
      s.classList.toggle("auto", elapsed != null);
      let f;
      if (elapsed != null) { const st = DUR.slice(0, i).reduce((a, b) => a + b, 0); f = Math.max(0, Math.min(1, (elapsed - st) / DUR[i])); }
      else f = i < cur.scene ? 1 : i > cur.scene ? 0 : (cur.step + 1) / STEPS[i];
      s.firstChild.style.width = f * 100 + "%";
    });
  }

  /* automatic 120-second mode */
  const SCHEDULE = [];
  { let t = 0; DUR.forEach((d, si) => { for (let k = 0; k < STEPS[si]; k++) SCHEDULE.push({ t: t + (d * k) / STEPS[si], scene: si, step: k }); t += d; }); }
  const auto = { on: false, t0: 0, raf: 0 };
  const fmt = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
  function startAuto() {
    auto.on = true; auto.t0 = performance.now();
    document.body.classList.add("auto");
    cur = { scene: -1, step: 0 };
    scenes.forEach((s) => s.classList.remove("active", ...Array.from({ length: 6 }, (_, k) => "s" + k)));
    go(0, 0, { fromAuto: true });
    const tick = (now) => {
      if (!auto.on) return;
      const el = (now - auto.t0) / 1000;
      let target = SCHEDULE[0];
      for (const s of SCHEDULE) if (s.t <= el) target = s;
      if (target.scene !== cur.scene || target.step !== cur.step) go(target.scene, target.step, { fromAuto: true });
      renderProgress(Math.min(el, TOTAL));
      $("#auto-label").textContent = `Stop ${fmt(Math.max(0, TOTAL - el) + 0.999)}`;
      if (el >= TOTAL) { stopAuto(true); return; }
      auto.raf = requestAnimationFrame(tick);
    };
    auto.raf = requestAnimationFrame(tick);
  }
  function stopAuto(finished) {
    if (!auto.on) return;
    auto.on = false; cancelAnimationFrame(auto.raf);
    document.body.classList.remove("auto");
    $("#auto-label").textContent = finished ? "Auto 2:00 ✓" : "Auto 2:00";
    if (finished) renderProgress(TOTAL); else renderProgress();
  }

  /* fullscreen */
  function toggleFS() {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen?.().catch(() => {});
    else document.exitFullscreen?.();
  }

  /* sources */
  const srcDlg = $("#sources");
  const openSources = () => { srcDlg.hidden = false; $("#src-close").focus(); };
  const closeSources = () => { srcDlg.hidden = true; document.activeElement?.blur(); };

  /* input */
  addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    if (!srcDlg.hidden) { if (e.key === "Escape" || e.key.toLowerCase() === "s") { e.preventDefault(); closeSources(); } return; }
    const k = e.key;
    if (["ArrowRight", "PageDown", " ", "Enter"].includes(k)) { e.preventDefault(); if (!e.repeat) next(); }
    else if (["ArrowLeft", "PageUp", "Backspace"].includes(k)) { e.preventDefault(); if (!e.repeat) prev(); }
    else if (k === "Home") { e.preventDefault(); restart(); }
    else if (k === "End") { e.preventDefault(); go(scenes.length - 1, STEPS[scenes.length - 1] - 1); }
    else if (/^[1-5]$/.test(k)) go(+k - 1, 0);
    else switch (k.toLowerCase()) {
      case "f": toggleFS(); break;
      case "a": auto.on ? stopAuto() : startAuto(); break;
      case "r": restart(); break;
      case "s": openSources(); break;
    }
  });
  const btn = (id, fn) => $(id).addEventListener("click", (e) => { fn(); e.currentTarget.blur(); });
  btn("#btn-prev", prev); btn("#btn-next", next); btn("#btn-restart", restart);
  btn("#btn-auto", () => (auto.on ? stopAuto() : startAuto()));
  btn("#btn-fs", toggleFS); btn("#btn-src", openSources);
  $("#src-close").addEventListener("click", closeSources);
  srcDlg.addEventListener("click", (e) => { if (e.target === srcDlg) closeSources(); });
  let mouseT;
  addEventListener("mousemove", () => { document.body.classList.add("mouse"); clearTimeout(mouseT); mouseT = setTimeout(() => document.body.classList.remove("mouse"), 2200); });

  /* ---------------------------------------------------------------- init */
  buildMap(); buildOLP(); buildHemi(); buildDilemma(); buildPatterns(); buildScene5();
  fit();
  const m = location.hash.match(/^#(\d)(?:\.(\d))?/);
  const startScene = m ? +m[1] - 1 : 0, startStep = m && m[2] ? +m[2] - 1 : 0;
  // wait for fonts so the first frame is typeset correctly
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(() => requestAnimationFrame(() => go(startScene, startStep)));

  // test hook
  window.__story = { go, next, prev, startAuto, stopAuto, get state() { return { ...cur, auto: auto.on }; }, SCHEDULE, castVote };
})();
