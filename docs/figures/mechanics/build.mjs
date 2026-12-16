// Fig 1 - the vote sorter. Every coin is one MEP's vote on a migration vote.
// It slides along a channel and drops into the first cage that matches:
// "with my group" (big column), else the kind of break (PLAN.md 2.4 F).
// Stack heights are the real shares from data.json (python data.py).
//
//   node docs/figures/mechanics/build.mjs [--light]
// Needs the anatomy skill kit (set ANATOMY to its folder if it moved).

import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ANATOMY = process.env.ANATOMY ?? "/home/rezali/.claude/skills/anatomy";
const k = await import(pathToFileURL(join(ANATOMY, "kit/iso-kit.mjs")).href);
const { kitScript } = await import(pathToFileURL(join(ANATOMY, "scripts/inline-kit.mjs")).href);

const HERE = dirname(fileURLToPath(import.meta.url));
const theme = process.argv.includes("--light") ? "light" : "dark";
const DATA = JSON.parse(readFileSync(join(HERE, "data.json"), "utf8"));

// ---------------------------------------------------------------- true model
const KINDS = ["party_and_country", "party_only", "country_only", "alone", "no_party_peer"];
const NAMES = {
  group: "with their group",
  party_and_country: "broke, with party and country",
  party_only: "broke, with party only",
  country_only: "broke, with country only",
  alone: "broke, alone",
  no_party_peer: "broke, no party colleague present",
};
const model = {};
for (const [term, t] of Object.entries(DATA.terms)) {
  model[term] = {
    votes: t.votes,
    present: t.present_mep_votes,
    defections: t.defections,
    // share filled in each cage: group = of all present votes, others = of all breaks
    fill: [t.follow_group / t.present_mep_votes, ...KINDS.map((kd) => t.kinds[kd] / t.defections)],
    // chance a coin goes to each cage: the real probabilities
    odds: [t.follow_group / t.present_mep_votes, ...KINDS.map((kd) => t.kinds[kd] / t.present_mep_votes)],
    groupAI: t.group_ai,
    countryAI: t.country_ai,
  };
}

// ---------------------------------------------------------------- world plan
const WIDTH = 640, HEIGHT = 420;
const PLATE = { x: -156, y: -48, w: 312, d: 96, r: 8 };
const PLATE_H = 12, FOOT_H = 5;

const CUP_H = 4;                 // base cup of each cage
const CAGE_TOP = 40;             // top collar starts here
const COLLAR_H = 3;
const FILL_Z0 = CUP_H, FILL_SPAN = CAGE_TOP - CUP_H;
const CAGES = [
  { x: -72, r: 15 },             // with group
  { x: -28, r: 8 }, { x: 2, r: 8 }, { x: 32, r: 8 }, { x: 62, r: 8 }, { x: 92, r: 8 },
];
const BAR = { x: -118, y: -7, w: 238, d: 14, r: 2 };
const BAR_Z = 46, BAR_H = 3, BAR_TOP = BAR_Z + BAR_H;
const RAIL_H = 3.2;
const HOPPER = { x: -150, y: -15, w: 32, d: 30, r: 3 };
const HOPPER_Z = 44, HOPPER_H = 16;
const POSTS = [[-134, 0, HOPPER_Z], [114, 0, BAR_Z]];
const KNOB = [130, 30];
const COIN_R = 3.4, COIN_H = 1.2;

const P = k.fitProjection(
  [...k.boxCorners(PLATE, -PLATE_H - FOOT_H, 0), [HOPPER.x, HOPPER.y, HOPPER_Z + HOPPER_H + 6], [BAR.x + BAR.w, 0, BAR_TOP + RAIL_H]],
  WIDTH, HEIGHT, { pad: 26, azimuth: 36 },
);

const at = (p) => k.iso(p, P);
const S = (paths, style) => k.solidSvg(paths, style);
const L = (d, style) => k.lineSvg(d, style);
const D = (points, style) => k.dotsSvg(points, style);
const byDepth = (items, xy = (v) => v) =>
  [...items].sort((a, b) => k.depthOf([...xy(a), 0], P) - k.depthOf([...xy(b), 0], P));

// ---------------------------------------------------------------- base
function base() {
  const out = [`<path class="iso-halo" d="${k.haloOf(PLATE, -PLATE_H - FOOT_H, PLATE_H, P)}"/>`];
  for (const [x, y] of byDepth(k.corners(PLATE, 22))) {
    out.push(S(k.cylinder(x, y, 7, -PLATE_H - FOOT_H, 1.6, P, 28), { tone: "lo" }));
    out.push(S(k.cylinder(x, y, 5.4, -PLATE_H - FOOT_H + 1.6, FOOT_H - 1.6, P, 28), { tone: "mid" }));
  }
  out.push(S(k.slabOf(PLATE, -PLATE_H, PLATE_H, P, 8, 1.6), { tone: "mid", inner: L(k.sideSeam(PLATE, -5, P, 8), { tone: "faint" }) }));
  out.push(L(k.planOutline(k.insetPlan(PLATE, 5), 0, P), { tone: "lo" }));
  const screws = k.corners(PLATE, 11);
  out.push(L(screws.map(([x, y]) => k.ring(x, y, 2.2, 0, P, 16)).join(""), { tone: "lo" }));
  out.push(D(screws.map(([x, y]) => at([x, y, 0])), { size: 0.5 }));

  // label plate, front left
  const label = { x: -146, y: 18, w: 40, d: 16, r: 1.5 };
  out.push(S(k.slabOf(label, 0, 0.8, P, 4), { tone: "lo", crease: "none" }));
  out.push(L(k.planOutline(k.insetPlan(label, 1.6), 0.8, P, 4), { tone: "faint" }));
  [[26, 21.5], [20, 25], [14, 28.5]].forEach(([len, y]) =>
    out.push(L(k.lineOnTop([label.x + 5, y], [label.x + 5 + len, y], 0.8, P), { tone: "lo", free: true })));
  out.push(D([at([label.x + 36, label.y + 4, 0.8]), at([label.x + 36, label.y + 12, 0.8])], { size: 0.4 }));
  return out.join("");
}

// ---------------------------------------------------------------- hopper and posts
function post([x, y, top], r = 4) {
  const out = [];
  out.push(S(k.cylinder(x, y, r + 2.4, 0, 3, P, 28), { tone: "mid" }));
  out.push(S(k.cylinder(x, y, r, 3, top - 3 - 4, P, 24), { tone: "mid", crease: "none", inner: L(k.sideArc(x, y, r, top * 0.55, P, 16), { tone: "faint" }) }));
  out.push(S(k.cylinder(x, y, r + 1.6, top - 4, 4, P, 24), { tone: "mid" }));
  out.push(D(k.pointsAt([[x - r - 1.2, y, 3], [x + r + 1.2, y, 3]].map((p) => p), P), { size: 0.4 }));
  return out.join("");
}

function hopper() {
  const out = [post(POSTS[0], 4.5)];
  out.push(S(k.slabOf(k.insetPlan(HOPPER, -1), HOPPER_Z, 2, P, 4, 0.5), { tone: "mid" }));
  out.push(S(k.slabOf(HOPPER, HOPPER_Z + 2, HOPPER_H - 2, P, 4, 0.8), { tone: "mid", inner: L(k.sideSeam(HOPPER, HOPPER_Z + 9, P, 4), { tone: "faint" }) }));
  const mouth = k.insetPlan(HOPPER, 4);
  out.push(L(k.planOutline(mouth, HOPPER_Z + HOPPER_H, P, 4), { tone: "lo" }));
  // throat that feeds the channel
  out.push(S(k.slabOf({ x: HOPPER.x + HOPPER.w, y: -6, w: 4, d: 12, r: 1 }, BAR_Z - 1, BAR_H + 3, P, 2, 0.4), { tone: "mid" }));
  // a few coins waiting on top, slightly offset like a loose pile
  [[-136, -4, 0], [-131, 3, 1], [-140, 5, 2], [-133, -2, 3]].forEach(([x, y, i]) =>
    out.push(S(k.cylinder(x, y, COIN_R, HOPPER_Z + HOPPER_H + i * COIN_H, COIN_H, P, 24), { tone: "hi" })));
  out.push(D([[HOPPER.x + 3, HOPPER.y + 3], [HOPPER.x + HOPPER.w - 3, HOPPER.y + 3], [HOPPER.x + 3, HOPPER.y + HOPPER.d - 3], [HOPPER.x + HOPPER.w - 3, HOPPER.y + HOPPER.d - 3]]
    .map(([x, y]) => at([x, y, HOPPER_Z + HOPPER_H])), { size: 0.45 }));
  return out.join("");
}

// ---------------------------------------------------------------- cages
// Each cage: cup, back rod, [falling coin], stack, front rods, hoops, collar.
const rodAngles = (r) => [-90, 30, 150].map((deg) => (deg * Math.PI) / 180).map((a) => [Math.cos(a) * (r - 0.9), Math.sin(a) * (r - 0.9)]);

function cage(c, index) {
  const { x, r } = c;
  const inner = r - 1.8;
  const out = [`<g data-cage="${index}">`];
  out.push(S(k.cylinder(x, 0, r + 1.4, 0, 1.4, P, 40), { tone: "lo" }));
  out.push(S(k.cylinder(x, 0, r, 1.4, CUP_H - 1.4, P, 48, 0.4), { tone: "mid" }));
  out.push(L(k.ring(x, 0, inner, CUP_H, P, 40), { tone: "faint" }));
  const rods = rodAngles(r);
  const front = (p) => p[0] * Math.cos((36 * Math.PI) / 180) + p[1] * Math.sin((36 * Math.PI) / 180) > 0;
  const rodSvg = (p) => S(k.cylinder(x + p[0], p[1], 0.8, CUP_H, CAGE_TOP - CUP_H, P, 12), { tone: "mid", crease: "none" });
  rods.filter((p) => !front(p)).forEach((p) => out.push(rodSvg(p)));
  out.push(`<g data-part="hoops-back"></g>`);
  out.push(`<g data-part="stack"></g>`);
  out.push(`<g data-part="drop" style="display:none">${S(k.cylinder(x, 0, Math.min(COIN_R, inner), 0, COIN_H, P, 24), { tone: "hi", lit: true })}</g>`);
  rods.filter(front).forEach((p) => out.push(rodSvg(p)));
  out.push(`<g data-part="hoops"></g>`);
  out.push(S(k.cylinder(x, 0, r + 0.6, CAGE_TOP, COLLAR_H, P, 48, 0.4), { tone: "mid" }));
  out.push(L(k.ring(x, 0, r - 1.6, CAGE_TOP + COLLAR_H, P, 40), { tone: "lo" }));
  out.push(D(rods.map((p) => at([x + p[0], p[1], CAGE_TOP + COLLAR_H])), { size: 0.4 }));
  out.push(`</g>`);
  return out.join("");
}

// ---------------------------------------------------------------- channel
function channel() {
  const out = [];
  out.push(post(POSTS[1], 3.6));
  out.push(S(k.slabOf(BAR, BAR_Z, BAR_H, P, 3, 0.5), { tone: "mid" }));
  // slots over each cage, closed outlines
  for (const c of CAGES) out.push(L(k.planOutline({ x: c.x - COIN_R - 1.2, y: -COIN_R - 0.8, w: 2 * COIN_R + 2.4, d: 2 * COIN_R + 1.6, r: 2.4 }, BAR_TOP, P, 4), { tone: "lo" }));
  out.push(S(k.slabOf({ x: BAR.x, y: BAR.y, w: BAR.w, d: 2, r: 0.6 }, BAR_TOP, RAIL_H, P, 2, 0.3), { tone: "mid" }));
  out.push(`<g data-part="coins"></g>`);
  out.push(S(k.slabOf({ x: BAR.x, y: BAR.y + BAR.d - 2, w: BAR.w, d: 2, r: 0.6 }, BAR_TOP, RAIL_H, P, 2, 0.3), { tone: "mid" }));
  out.push(D([-108, -40, 40, 108].map((xx) => at([xx, BAR.y + BAR.d - 1, BAR_TOP + RAIL_H])), { size: 0.4 }));
  // end stop
  out.push(S(k.slabOf({ x: BAR.x + BAR.w - 3, y: BAR.y - 1, w: 4, d: BAR.d + 2, r: 1 }, BAR_TOP, RAIL_H + 2, P, 2, 0.4), { tone: "mid" }));
  return out.join("");
}

// ---------------------------------------------------------------- cohesion dials
// Two dial gauges: Agreement Index of groups (left) and of countries (right), 0 to 1 over 270 degrees.
const DIALS = [[-34, 33], [-4, 33]];
const DIAL_R = 10, DIAL_Z = 4, DIAL_H = 3, DIAL_TOP = DIAL_Z + DIAL_H;
const SWEEP_FROM = (-135 * Math.PI) / 180, SWEEP = (270 * Math.PI) / 180;
const dialNeedle = (cx, cy, value) => {
  const a = SWEEP_FROM + SWEEP * value;
  return k.lineOnTop([cx - Math.sin(a) * 2.2, cy + Math.cos(a) * 2.2], [cx + Math.sin(a) * (DIAL_R - 3.2), cy - Math.cos(a) * (DIAL_R - 3.2)], DIAL_TOP + 0.2, P);
};
function dials() {
  const out = [];
  const tray = { x: DIALS[0][0] - 14, y: DIALS[0][1] - 13, w: DIALS[1][0] - DIALS[0][0] + 28, d: 26, r: 3 };
  out.push(S(k.slabOf(tray, 0, 1.6, P, 4, 0.5), { tone: "lo" }));
  out.push(D(k.corners(tray, 2.6).map(([x, y]) => at([x, y, 1.6])), { size: 0.4 }));
  for (const [x, y] of DIALS) {
    out.push(S(k.cylinder(x, y, DIAL_R + 1.2, 1.6, DIAL_Z - 1.6, P, 48), { tone: "mid" }));
    out.push(S(k.cylinder(x, y, DIAL_R, DIAL_Z, DIAL_H, P, 56, 0.5), { tone: "hi", crease: "lo" }));
    out.push(L(k.knurl(x, y, DIAL_R, DIAL_TOP - 1.6, DIAL_TOP, 60, P, 0.3), { tone: "lo" }));
    out.push(L(k.ring(x, y, DIAL_R - 1.4, DIAL_TOP, P, 48), { tone: "lo" }));
    const t = k.radialTicks(x, y, DIAL_R - 1.8, 20, 5, DIAL_TOP, [1, 2], P, SWEEP_FROM, SWEEP);
    out.push(L(t.minor, { tone: "lo" }), L(t.major, { tone: "mid" }));
    out.push(L(k.ring(x, y, 1.2, DIAL_TOP, P, 16), { tone: "mid" }));
  }
  DIALS.forEach(([x, y], i) => out.push(`<path data-part="needle${i}" class="iso-line" data-tone="hi" data-free="" d="${dialNeedle(x, y, 0)}" style="stroke-width:1"/>`));
  return out.join("");
}

// ---------------------------------------------------------------- term knob
const knobPointer = (term) => {
  const a = ((term === "9" ? -40 : 40) * Math.PI) / 180;
  return k.lineOnTop([KNOB[0] - Math.sin(a) * 1.5, KNOB[1] + Math.cos(a) * 1.5], [KNOB[0] + Math.sin(a) * 6, KNOB[1] - Math.cos(a) * 6], 9, P);
};
function knob() {
  const out = [];
  const boss = { x: KNOB[0] - 12, y: KNOB[1] - 11, w: 24, d: 22, r: 3 };
  out.push(S(k.slabOf(boss, 0, 2, P, 4, 0.5), { tone: "mid" }));
  out.push(D([-40, 40].map((deg) => { const a = (deg * Math.PI) / 180; return at([KNOB[0] + Math.sin(a) * 9.5, KNOB[1] - Math.cos(a) * 9.5, 2]); }), { size: 0.55, tone: "hi" }));
  out.push(S(k.cylinder(KNOB[0], KNOB[1], 7.5, 2, 2, P, 36), { tone: "lo" }));
  out.push(S(k.cylinder(KNOB[0], KNOB[1], 6.5, 4, 5, P, 36), { tone: "mid" }));
  out.push(L(k.knurl(KNOB[0], KNOB[1], 6.5, 4, 9, 36, P), { tone: "lo" }));
  out.push(`<path data-part="pointer" class="iso-line" data-tone="hi" d="${knobPointer("9")}" style="stroke-width:1"/>`);
  out.push(D([at([KNOB[0], KNOB[1], 9])], { size: 0.5, tone: "hi" }));
  return out.join("");
}

// ---------------------------------------------------------------- assemble
const cagesInOrder = byDepth(CAGES.map((c, i) => ({ c, i })), ({ c }) => [c.x, 0]);
const svg = k.figureSvg({
  width: WIDTH,
  height: HEIGHT,
  label: "A coin sorter on a base plate. Coins, one per MEP vote on a migration vote, leave a hopper, slide along a channel and drop into one of six cages: a tall column for votes that followed the MEP's political group, then five small cages for the kinds of break. Stack heights show the real shares; a knob switches between term 9 and term 10.",
  body: [base(), dials(), knob(), hopper(), ...cagesInOrder.map(({ c, i }) => cage(c, i)), channel()],
});

const live = `
const P = ${JSON.stringify(P)};
const MODEL = ${JSON.stringify(model)};
const NAMES = ${JSON.stringify([NAMES.group, ...KINDS.map((kd) => NAMES[kd])])};
const CAGES = ${JSON.stringify(CAGES)};
const FILL_Z0 = ${FILL_Z0}, FILL_SPAN = ${FILL_SPAN}, BAR_TOP = ${BAR_TOP}, BAR_Z = ${BAR_Z}, COIN_R = ${COIN_R}, COIN_H = ${COIN_H};
const START_X = ${HOPPER.x + HOPPER.w + 2};
const KNOB = ${JSON.stringify(KNOB)};
const DIALS = ${JSON.stringify(DIALS)}, DIAL_R = ${DIAL_R}, DIAL_TOP = ${DIAL_TOP}, SWEEP_FROM = ${SWEEP_FROM}, SWEEP = ${SWEEP};
const dialNeedle = ${dialNeedle.toString().replace("k.lineOnTop", "lineOnTop")};
const gauge = [0, 0];
const knobPointer = ${knobPointer.toString().replace("k.lineOnTop", "lineOnTop")};
const stage = document.querySelector(".iso-stage");
const svg = stage.querySelector("svg");
const readout = document.querySelector("[data-readout]");
const pointer = svg.querySelector('[data-part="pointer"]');
const coinLayer = svg.querySelector('[data-part="coins"]');
const needles = [0, 1].map((i) => svg.querySelector('[data-part="needle' + i + '"]'));
const still = matchMedia("(prefers-reduced-motion: reduce)");
const cages = CAGES.map((c, i) => {
  const g = svg.querySelector('[data-cage="' + i + '"]');
  return { ...c, stack: g.querySelector('[data-part="stack"]'), hoops: g.querySelector('[data-part="hoops"]'), hoopsBack: g.querySelector('[data-part="hoops-back"]'), drop: g.querySelector('[data-part="drop"]'), level: 0, shown: -1, falling: null };
});
const fmt = (v) => (v * 100).toFixed(1) + "%";
let term = "9", touring = true, idle = 0, clock = 0, spawnIn = 0.3, visible = false, frame = 0, last = 0;
const coins = [];
const pick = (odds) => { let u = Math.random() * odds.reduce((a, b) => a + b, 0); for (let i = 0; i < odds.length; i++) { u -= odds[i]; if (u <= 0) return i; } return 0; };

function drawStack(c) {
  const h = Math.max(0.6, c.level * FILL_SPAN);
  const top = FILL_Z0 + h;
  c.stack.innerHTML = solidSvg(cylinder(c.x, 0, c.r - 1.8, FILL_Z0, h, P, 40), { tone: "hi", crease: "lo" })
    + lineSvg([0.25, 0.5, 0.75].filter((s) => FILL_Z0 + s * FILL_SPAN < top - 1).map((s) => sideArc(c.x, 0, c.r - 1.8, FILL_Z0 + s * FILL_SPAN, P, 24)).join(""), { tone: "lo" });
  // wire hoops at 25 / 50 / 75 %: the whole ring is drawn behind the stack (the stack hides its middle),
  // and the front half again in front of it, so each hoop wraps the stack.
  const hoopZ = [0.25, 0.5, 0.75].map((s) => FILL_Z0 + s * FILL_SPAN);
  c.hoopsBack.innerHTML = lineSvg(hoopZ.map((z) => ring(c.x, 0, c.r - 0.9, z, P, 40)).join(""), { tone: "faint" });
  c.hoops.innerHTML = lineSvg(hoopZ.map((z) => sideArc(c.x, 0, c.r - 0.9, z, P, 24)).join(""), { tone: "faint" });
  c.top = top;
}
function say() {
  const m = MODEL[term];
  const text = "term " + term + " · " + fmt(m.fill[0]) + " follow their group";
  if (readout.textContent !== text) readout.textContent = text;
  stage.setAttribute("aria-valuetext", text + "; of " + m.defections.toLocaleString("en") + " breaks: " + NAMES.slice(1).map((n, i) => n + " " + fmt(m.fill[i + 1])).join(", "));
}
function setTerm(next) { term = next; pointer.setAttribute("d", knobPointer(term)); say(); }
function spawn() {
  const target = pick(MODEL[term].odds);
  const el = document.createElementNS("http://www.w3.org/2000/svg", "g");
  el.innerHTML = solidSvg(cylinder(0, 0, COIN_R, 0, COIN_H, P, 24), { tone: "hi", lit: true });
  coinLayer.appendChild(el);
  coins.push({ el, x: START_X, target, speed: 0 });
}
function tick(now) {
  const dt = last ? Math.min((now - last) / 1000, 1 / 30) : 1 / 60;
  last = now;
  const calm = still.matches;
  if (touring && !calm) { clock += dt; if (clock > 9) { clock = 0; setTerm(term === "9" ? "10" : "9"); } }
  // stacks and needles ease to the true values of the chosen term
  let moving = false;
  [MODEL[term].groupAI, MODEL[term].countryAI].forEach((want, i) => {
    gauge[i] = calm ? want : gauge[i] + (want - gauge[i]) * (1 - Math.exp(-dt / 0.6));
    if (Math.abs(want - gauge[i]) < 1e-4) gauge[i] = want; else moving = true;
    needles[i].setAttribute("d", dialNeedle(DIALS[i][0], DIALS[i][1], gauge[i]));
  });
  cages.forEach((c, i) => {
    const want = MODEL[term].fill[i];
    c.level = calm ? want : c.level + (want - c.level) * (1 - Math.exp(-dt / 0.5));
    if (Math.abs(want - c.level) < 1e-4) c.level = want; else moving = true;
    if (Math.abs(c.level - c.shown) > 2e-4) { c.shown = c.level; drawStack(c); }
  });
  if (!calm) {
    spawnIn -= dt;
    if (spawnIn <= 0) { spawn(); spawnIn = 0.55 + Math.random() * 0.35; }
    for (let j = coins.length - 1; j >= 0; j--) {
      const coin = coins[j];
      const goal = CAGES[coin.target].x;
      coin.speed = Math.min(70, coin.speed + 140 * dt);
      coin.x = Math.min(goal, coin.x + coin.speed * dt);
      coin.el.setAttribute("transform", translateAlong(P, [coin.x, 0, BAR_TOP]));
      if (coin.x >= goal) {
        coin.el.remove(); coins.splice(j, 1);
        const c = cages[coin.target];
        c.falling = { z: BAR_Z - COIN_H, v: 0 };
        c.drop.style.display = "";
      }
    }
    cages.forEach((c) => {
      if (!c.falling) return;
      c.falling.v += 380 * dt; c.falling.z -= c.falling.v * dt;
      if (c.falling.z <= c.top) { c.falling = null; c.drop.style.display = "none"; return; }
      c.drop.setAttribute("transform", translateAlong(P, [0, 0, c.falling.z]));
    });
  }
  frame = visible && (!calm || moving) ? requestAnimationFrame(tick) : 0;
}
const run = () => { if (!frame && visible) { last = 0; frame = requestAnimationFrame(tick); } };
const choose = (next) => { touring = false; clock = 0; setTerm(next); clearTimeout(idle); idle = setTimeout(() => { touring = true; }, 12000); run(); };
new IntersectionObserver((e) => { visible = e[e.length - 1].isIntersecting; if (visible) run(); }, { rootMargin: "120px 0px" }).observe(stage);
stage.addEventListener("click", () => choose(term === "9" ? "10" : "9"));
stage.addEventListener("keydown", (e) => {
  if (e.key === "ArrowLeft" || e.key === "9") { e.preventDefault(); choose("9"); }
  if (e.key === "ArrowRight" || e.key === "0") { e.preventDefault(); choose("10"); }
});
if (still.matches) touring = false;
setTerm("9");
cages.forEach((c, i) => { c.level = MODEL[term].fill[i]; drawStack(c); c.shown = c.level; });
[MODEL[term].groupAI, MODEL[term].countryAI].forEach((v, i) => { gauge[i] = v; needles[i].setAttribute("d", dialNeedle(DIALS[i][0], DIALS[i][1], v)); });
`;

const m9 = model["9"], m10 = model["10"];
const pct = (v) => (v * 100).toFixed(1) + "%";
const body = k.plateHtml({
  fig: "Fig 1",
  title: "Group or country: the vote sorter",
  hint: "Click, or ← / →, to switch term 9 / 10",
  readout: `term 9 · ${pct(m9.fill[0])} follow their group`,
  keys: [
    { mark: "lit", label: "One MEP's vote on its way to a cage" },
    { mark: "raised", label: "Stacks: real shares. Tall column = % of all votes; small cages = % of breaks" },
    { mark: "edge", label: "Dials: cohesion (Agreement Index, 0 to 1) of groups, left, and of countries, right" },
  ],
  caption:
    `Each coin is one MEP's vote on a migration vote. If it matches the majority of the MEP's political group it drops into the tall column; ` +
    `otherwise it is a break, sorted by whom the MEP voted with instead. Cages, left to right: with group; broke with party and country; party only; country only; alone; no party colleague present. ` +
    `Term 9: ${DATA.terms["9"].votes} votes, ${pct(m9.fill[0])} follow the group, and of ${m9.defections.toLocaleString("en")} breaks ${pct(m9.fill[2])} follow the national party only against ${pct(m9.fill[3])} the country only. ` +
    `Term 10: ${DATA.terms["10"].votes} votes, ${pct(m10.fill[0])}, ${pct(m10.fill[2])} and ${pct(m10.fill[3])}. ` +
    `Average cohesion (Agreement Index): groups ${m9.groupAI} / ${m10.groupAI}, countries ${m9.countryAI} / ${m10.countryAI}. ` +
    `Provisional: 490 migration votes (rule of 16 Dec), HowTheyVote release ${DATA.release}; coin flow follows the real odds.`,
  body: `<div class="iso-stage" tabindex="0" role="slider" aria-label="Vote sorter: arrow keys switch between term 9 and term 10" aria-valuemin="9" aria-valuemax="10" aria-valuenow="9">${svg}</div>`,
});

const file = theme === "light" ? "vote-sorter-light.html" : "vote-sorter.html";
const SEARCH = "An interactive isometric drawing of a coin sorter that explains how European Parliament votes on migration are classified. Each coin is one MEP's vote; it drops into a tall column if it follows the MEP's political group, or into one of five cages by the kind of break. A knob switches between parliamentary terms 9 and 10, and two dials compare the cohesion of groups and countries.";
const html = k.pageHtml({ title: "Group or country: the vote sorter", theme, body, script: kitScript() + live, width: 700 })
  .replace("</title>", `</title><meta name="claude:search" content="${SEARCH}">`);
writeFileSync(join(HERE, file), html);
console.log("wrote", file);
