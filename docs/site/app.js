/* Group or country? The code of docs/index.html.

   All numbers come from window.DATA (docs/site/data.js, written by
   src/export_site.py). This file only draws them: plain JavaScript and SVG,
   no library, so every line can be read and explained.

   Parts:  0. helpers   1. the tour (map, hemicycle...)   2. groups and countries
           3. coalitions map   4. after Ukraine   5. predict   6. every vote  */

const D = window.DATA;

/* ------------------------------------------------------------------------ */
/* 0. Helpers                                                                */
/* ------------------------------------------------------------------------ */

const $ = (id) => document.getElementById(id);
const SVG_NS = "http://www.w3.org/2000/svg";

/** Create one SVG element, e.g. svg("circle", {cx: 10, cy: 10, r: 4}). */
function svg(tag, attrs = {}, text) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

/** Create one HTML element with text and attributes. */
function html(tag, text = "", attrs = {}) {
  const node = document.createElement(tag);
  node.textContent = text;
  for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
  return node;
}

const percent = (share, digits = 0) => (100 * share).toFixed(digits) + "%";
const sum = (list) => list.reduce((a, b) => a + b, 0);
const niceDate = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });

/** Write a text into every element marked data-fill="key". */
function fill(key, text) {
  document.querySelectorAll(`[data-fill="${key}"]`).forEach((node) => { node.textContent = text; });
}

/** A row of buttons where exactly one is pressed. Calls onChange(value). */
function toggle(containerId, options, initial, onChange) {
  const box = $(containerId);
  box.replaceChildren();
  for (const [value, label] of options) {
    const button = html("button", label, { type: "button", "aria-pressed": String(value === initial) });
    button.addEventListener("click", () => {
      box.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b === button)));
      onChange(value);
    });
    box.append(button);
  }
}

/* One tooltip for the whole page. tip(node, title, lines) shows it on hover. */
const tooltip = $("tooltip");
function tip(node, title, lines = []) {
  node.addEventListener("pointerenter", () => {
    tooltip.replaceChildren(html("b", title), ...lines.map((line) => html("div", line)));
    tooltip.classList.add("on");
  });
  node.addEventListener("pointermove", (event) => {
    const x = Math.min(event.clientX + 14, window.innerWidth - tooltip.offsetWidth - 8);
    tooltip.style.left = x + "px";
    tooltip.style.top = event.clientY + 16 + "px";
  });
  node.addEventListener("pointerleave", () => tooltip.classList.remove("on"));
}

/* Political groups, from the left of the room to the right, with their colour
   (the same colours as the poster). */
const GROUP_ORDER = ["GUE_NGL", "GREEN_EFA", "SD", "RENEW", "EPP", "ECR", "ID", "PFE", "ESN", "NI"];
const GROUP_COLOUR = {
  GUE_NGL: "#8c1c2b", GREEN_EFA: "#2e9e3f", SD: "#ec4647", RENEW: "#f2a600", EPP: "#3b9bf0",
  ECR: "#1f5fa8", ID: "#22264f", PFE: "#22264f", ESN: "#8a5a2b", NI: "#a3a29a",
};
const groupName = (code) => (code === "NI" ? "No group" : D.groups[code] || code);
const countryName = (code) => D.countries[code] || code;

const CHOICE = {   // how one MEP voted (short codes of data.js)
  F: { label: "for", colour: "#138a72" }, A: { label: "against", colour: "#d2552d" },
  0: { label: "abstain", colour: "#8d8d8d" }, "-": { label: "absent", colour: "#e3dccb" },
};
const TERM_NAME = { 9: "2019–2024", 10: "2024–now" };
const INK = "#18213d", SOFT = "#5d6479", LINE = "#ddd5c3", BLUE = "#257de0", ORANGE = "#f47230";
const NAVY = "#0b1f4f", GOLD = "#c9a227";       // the colours of the EU flag, as in the storytelling deck

function swatch(colour) {
  const dot = html("i", "", { class: "swatch" });
  dot.style.setProperty("--c", colour);
  return dot;
}
function legendItem(colour, text) {
  const item = html("span");
  item.append(swatch(colour), text);
  return item;
}

/* ------------------------------------------------------------------------ */
/* 1. The tour: the picture on the right changes while the reader scrolls.   */
/*    Scenes after Hanane's storytelling deck (docs/story/), with real data. */
/* ------------------------------------------------------------------------ */

const count = (list, test) => list.filter(test).length;
const now = D.hemicycle.now, pact = D.hemicycle.pact;

// Facts for the text of the tour, all counted from the seats
const seatsPerCountry = {};
now.seats.forEach((s) => { seatsPerCountry[s.c] = (seatsPerCountry[s.c] || 0) + 1; });
const bySize = Object.entries(seatsPerCountry).sort((a, b) => b[1] - a[1]);
const biggest = bySize[0][0];
const fewest = bySize[bySize.length - 1][1];
const smallest = bySize.filter(([, n]) => n === fewest).map(([code]) => code);
const realGroups = new Set(now.seats.filter((s) => s.g !== "NI").map((s) => s.g));

const voted = (s) => s.p !== "-";
const eppVoted = pact.seats.filter((s) => s.g === "EPP" && voted(s));
const polishEpp = eppVoted.filter((s) => s.c === "POL");
const pactBreaks = count(pact.seats, (s) => s.b);
const pactPassed = D.votes.find((v) => v.id === pact.vote.id).result === "ADOPTED";
const bestScore = D.amendments.scores.find((s) => s.target.startsWith("(b)") && s.subset === "all amendments" && s.model === "logistic regression");

fill("seats-now", now.seats.length);
fill("n-countries", bySize.length);
fill("now-date", niceDate(now.vote.date));
fill("biggest", `${countryName(biggest)} has ${bySize[0][1]}`);
fill("biggest-n", bySize[0][1]);
fill("biggest-name", countryName(biggest));
fill("smallest", `${smallest.map(countryName).sort().join(", ").replace(/, ([^,]*)$/, " and $1")} have ${fewest} each`);
fill("pact-date", niceDate(pact.vote.date));
fill("pact-title", pact.vote.title.toLowerCase());
fill("pact-breaks", `${pactBreaks} MEPs`);
fill("epp-for", `${count(eppVoted, (s) => s.p === "F")} of the ${eppVoted.length} who voted`);
fill("pl-epp-against", `${count(polishEpp, (s) => s.p === "A")} of the ${polishEpp.length} who voted`);
fill("n-votes", D.counts.votes);
fill("n-amendments", D.amendments.total.toLocaleString("en-GB"));
fill("release", niceDate(D.release));
fill("all-votes", D.totals.votes.toLocaleString("en-GB"));
fill("all-mep-votes", (D.totals.mep_votes / 1e6).toFixed(1) + " million");
// The short answers on the four cards under the tour
fill("answer-1", `Their group. Since 2024, groups score ${D.unity.mean[10].groups.toFixed(2)} for unity, countries ${D.unity.mean[10].countries.toFixed(2)}.`);
fill("answer-2", `${D.coalitions[10].length} coalitions since 2024, drawn along group lines, not borders.`);
fill("answer-3", "Countries pulled together for about a year, then drifted apart again. Groups never moved.");
fill("answer-4", `Often. Knowing who wrote an amendment, we call which groups back it: score ${bestScore.macro_f1.toFixed(2)} out of 1.`);

/* ---- 1a. The map of the 27 countries, shaded by their number of MEPs ------ */
function drawEurope() {
  const map = window.EU_MAP, view = $("view-map");
  view.setAttribute("viewBox", `0 0 ${map.w} ${map.h}`);
  const most = bySize[0][1];
  // From a very light blue (few MEPs) to the blue of the EU flag (the most MEPs)
  const shade = (share) => "rgb(" + [222, 229, 245].map((c, i) => Math.round(c + ([0, 51, 153][i] - c) * share)).join(",") + ")";
  for (const outline of map.context) view.append(svg("path", { d: outline, class: "land" }));     // countries outside the EU
  for (const country of map.eu) {
    const seats = seatsPerCountry[D.iso2[country.iso]] || 0;
    const shape = svg("path", { d: country.d, class: "member", fill: shade(seats / most) });
    tip(shape, country.name, [`${seats} MEPs`]);
    view.append(shape);
  }
  for (const country of map.eu) {            // write the number on the countries large enough to hold it
    const seats = seatsPerCountry[D.iso2[country.iso]] || 0;
    if (seats >= 15) view.append(svg("text", { x: country.cx, y: country.cy + 7, fill: seats / most > 0.4 ? "#fff" : NAVY }, seats));
  }
}
drawEurope();

/* ---- 1b. Two invented patterns: vote by group, or vote by country --------- */
function drawPatterns() {
  const view = $("view-patterns");
  // One MEP = one token. Shape = political group (circle or square), colour = country (gold or navy).
  const token = (x, y, group, country) => (group === "circle"
    ? svg("circle", { cx: x, cy: y, r: 17, fill: country === 1 ? GOLD : NAVY })
    : svg("rect", { x: x - 16, y: y - 16, width: 32, height: 32, rx: 5, fill: country === 1 ? GOLD : NAVY }));
  const panels = [
    { x: 180, title: "Pattern A", subtitle: "the political family wins",
      sides: [[["circle", 1], ["circle", 2], ["circle", 1], ["circle", 2]], [["square", 1], ["square", 2], ["square", 1], ["square", 2]]] },
    { x: 540, title: "Pattern B", subtitle: "the country wins",
      sides: [[["circle", 1], ["square", 1], ["circle", 1], ["square", 1]], [["circle", 2], ["square", 2], ["circle", 2], ["square", 2]]] },
  ];
  for (const panel of panels) {
    view.append(svg("text", { x: panel.x, y: 44, "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: NAVY }, panel.title),
                svg("text", { x: panel.x, y: 70, "text-anchor": "middle", "font-size": 17, "font-style": "italic", fill: "#003399", style: "font-family: var(--display)" }, panel.subtitle));
    panel.sides.forEach((tokens, side) => {
      const centre = panel.x + (side === 0 ? -78 : 78), choice = side === 0 ? CHOICE.F : CHOICE.A;
      view.append(svg("rect", { x: centre - 58, y: 112, width: 116, height: 116, rx: 18, fill: "none", stroke: choice.colour, "stroke-width": 3 }),
                  svg("text", { x: centre, y: 254, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: choice.colour }, "voted " + choice.label));
      tokens.forEach(([group, country], i) => view.append(token(centre + (i % 2 ? 25 : -25), 170 + (i < 2 ? -25 : 25), group, country)));
    });
  }
  view.append(svg("line", { x1: 360, x2: 360, y1: 30, y2: 270, stroke: LINE, "stroke-width": 2 }));
  // Legend
  view.append(svg("circle", { cx: 150, cy: 318, r: 9, fill: SOFT }), svg("rect", { x: 166, y: 309, width: 18, height: 18, rx: 3, fill: SOFT }),
              svg("text", { x: 194, y: 323, "font-size": 14, fill: INK }, "shape = political group"),
              svg("circle", { cx: 400, cy: 318, r: 9, fill: GOLD }), svg("circle", { cx: 424, cy: 318, r: 9, fill: NAVY }),
              svg("text", { x: 442, y: 323, "font-size": 14, fill: INK }, "colour = country"));
}
drawPatterns();

/* ---- 1c. The hemicycle ---------------------------------------------------- */

/** Positions of n seats in a half circle, sorted from the left of the room to the right. */
function seatPositions(n) {
  const rows = 14, inner = 130, outer = 340, centreX = 360, centreY = 380;
  const radii = Array.from({ length: rows }, (_, i) => inner + ((outer - inner) * i) / (rows - 1));
  const perRow = radii.map((r) => Math.round((n * r) / sum(radii)));   // longer rows hold more seats
  perRow[rows - 1] += n - sum(perRow);                                 // rounding: fix on the last row
  const spots = [];
  radii.forEach((r, row) => {
    for (let j = 0; j < perRow[row]; j++) {
      const angle = Math.PI * (1 - (j + 0.5) / perRow[row]);          // pi = far left, 0 = far right
      spots.push({ x: centreX + r * Math.cos(angle), y: centreY - r * Math.sin(angle), angle, r });
    }
  });
  return spots.sort((a, b) => b.angle - a.angle || a.r - b.r);
}

const room = $("hemicycle");
let seating = null;        // the seating that is drawn now
let circles = [];          // its <circle> elements, same order as `seated`
let seated = [];
let current = 0;           // the step on screen
let chosenMep = now.seats.find((s) => s.c === biggest && s.g === "EPP") || now.seats[0];   // the MEP on the card
let myVote = null;         // the visitor's vote on the Pact law: "F", "A", "0", "skip" or null

/** Draw one circle per MEP. Seats are filled group by group, from the left to the right. */
function drawSeats(which) {
  seating = which;
  seated = [...which.seats].sort((a, b) =>
    GROUP_ORDER.indexOf(a.g) - GROUP_ORDER.indexOf(b.g) || a.c.localeCompare(b.c));
  const spots = seatPositions(seated.length);
  room.replaceChildren();
  circles = seated.map((seat, i) => {
    const circle = svg("circle", { cx: spots[i].x.toFixed(1), cy: spots[i].y.toFixed(1), r: 5.6 });
    tip(circle, seat.n, [`${groupName(seat.g)}, ${countryName(seat.c)}`,
      which === pact && myVote ? `Voted: ${CHOICE[seat.p].label}` : ""].filter(Boolean));
    circle.addEventListener("click", () => { if (which === now) showMep(seat); });
    room.append(circle);
    return circle;
  });
  room.append(svg("text", { id: "big-number", class: "big-number", x: 360, y: 345, "text-anchor": "middle" }),
              svg("text", { id: "big-label", class: "big-label", x: 360, y: 372, "text-anchor": "middle" }));
}

/* What each step of the tour shows. A step with `view` shows that picture.
   The other steps show the hemicycle: which seating, how to paint one seat,
   the big number in the middle and the caption under the room. */
const NEUTRAL = "#cfc8b6";
const STEPS = [
  { view: "view-map", caption: `The number on a country is how many MEPs it elects (seats as on ${niceDate(now.vote.date)}). Overseas regions are not shown.` },
  { view: "view-law", caption: "A simplified view of how most EU laws are made." },
  { seating: now, number: now.seats.length, label: "MEPs",
    caption: `Seats as on ${niceDate(now.vote.date)}, the newest vote in our data.`,
    paint: (s) => ({ fill: s.c === biggest ? GOLD : smallest.includes(s.c) ? "#003399" : NEUTRAL }) },
  { seating: now, number: realGroups.size, label: "political groups",
    caption: `From left to right: ${[...GROUP_ORDER].filter((g) => realGroups.has(g)).map(groupName).join(", ")}. ${count(now.seats, (s) => s.g === "NI")} MEPs sit in no group.`,
    paint: (s) => ({ fill: GROUP_COLOUR[s.g], ring: s.c === biggest }) },
  { seating: now, number: 3, label: "identities for every MEP",
    caption: "The bright seat is the MEP on the card. Click another seat to change.",
    paint: (s) => ({ fill: GROUP_COLOUR[s.g], opacity: s === chosenMep ? 1 : 0.3, ring: s === chosenMep, big: s === chosenMep }) },
  { seating: pact, number: () => (myVote ? `${pact.vote.for} to ${pact.vote.against}` : "?"),
    label: () => (myVote ? `for to against: ${pactPassed ? "adopted" : "rejected"}` : "vote first, then see the room"),
    caption: `The Parliament of ${niceDate(pact.vote.date)}: ${pact.seats.length} MEPs, before the 2024 election.`,
    paint: (s) => ({ fill: myVote ? CHOICE[s.p].colour : NEUTRAL }) },
  { view: "view-patterns", caption: "Two invented examples, to show the idea. This picture is an illustration, not data." },
  { seating: pact, number: pactBreaks, label: "MEPs broke from their group",
    caption: "Bright seats: MEPs who did not vote like most of their group. Faded seats: everyone else.",
    paint: (s) => ({ fill: CHOICE[s.p].colour, opacity: s.b ? 1 : 0.2, ring: s.b }) },
  { seating: pact, number: `${count(polishEpp, (s) => s.p === "A")} of ${polishEpp.length}`, label: "Polish EPP MEPs voted against",
    caption: `Bright seats: the ${count(pact.seats, (s) => s.c === "POL")} MEPs of Poland, coloured by how they voted.`,
    paint: (s) => ({ fill: CHOICE[s.p].colour, opacity: s.c === "POL" ? 1 : 0.16, ring: s.c === "POL" }) },
];

function showStep(index) {
  current = index;
  const step = STEPS[index];
  const value = (x) => (typeof x === "function" ? x() : x);        // some texts depend on the visitor's vote
  const view = step.view || "hemicycle";
  document.querySelectorAll(".stage .view").forEach((node) => node.classList.toggle("on", node.id === view));
  $("stage-caption").textContent = value(step.caption);
  if (step.view) return;

  if (step.seating !== seating) drawSeats(step.seating);
  circles.forEach((circle, i) => {
    const look = step.paint(seated[i]);
    circle.setAttribute("fill", look.fill);
    circle.setAttribute("opacity", look.opacity ?? 1);
    circle.setAttribute("r", look.big ? 10 : 5.6);
    circle.setAttribute("stroke", look.ring ? NAVY : "none");
    circle.setAttribute("stroke-width", look.ring ? 1.6 : 0);
  });
  $("big-number").textContent = value(step.number);
  $("big-number").style.fontSize = String(value(step.number)).length > 4 ? "36px" : "58px";   // long texts must fit between the seats
  $("big-label").textContent = value(step.label);
}

/* ---- 1d. The MEP card: three identities ----------------------------------- */
function showMep(seat) {
  chosenMep = seat;
  $("id-name").textContent = seat.n;
  $("id-country").textContent = countryName(seat.c);
  $("id-party").textContent = seat.q;
  $("id-group").textContent = groupName(seat.g);
  if (current === 4) showStep(4);                                  // move the bright seat
}
$("id-random").addEventListener("click", () => showMep(now.seats[Math.floor(Math.random() * now.seats.length)]));
showMep(chosenMep);

/* ---- 1e. The ballot: the visitor votes, then sees the real result --------- */
function castVote(choice) {
  myVote = choice;
  const ballot = $("ballot");
  ballot.classList.toggle("voted", choice !== "skip");
  ballot.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.vote === choice)));
  const like = { F: `You voted for, like ${pact.vote.for} MEPs. `, A: `You voted against, like ${pact.vote.against} MEPs. `, 0: `You abstained, like ${pact.vote.abstain} MEPs. `, skip: "" };
  $("ballot-result").textContent = like[choice] +
    `The law ${pactPassed ? "passed" : "was rejected"}: ${pact.vote.for} for, ${pact.vote.against} against. ${pact.vote.abstain} abstained and ${pact.vote.absent} were absent.`;
  $("legend-vote").hidden = false;
  $("ballot-note").hidden = false;
  drawSeats(pact);                                                 // so the seat tooltips now show each vote
  if (current === 5) showStep(5);
}
$("ballot").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => castVote(b.dataset.vote)));
$("ballot-skip").addEventListener("click", () => castVote("skip"));

// Legends inside the steps
$("legend-groups").append(...GROUP_ORDER.filter((g) => now.seats.some((s) => s.g === g))
  .map((g) => legendItem(GROUP_COLOUR[g], `${groupName(g)} ${count(now.seats, (s) => s.g === g)}`)));
$("legend-vote").append(...[["F", pact.vote.for], ["A", pact.vote.against], ["0", pact.vote.abstain], ["-", pact.vote.absent]]
  .map(([code, n]) => legendItem(CHOICE[code].colour, `${CHOICE[code].label} ${n}`)));

// The step that crosses the middle of the screen is the one we show
showStep(0);
const stepWatcher = new IntersectionObserver((entries) => {
  entries.forEach((entry) => { if (entry.isIntersecting) showStep(Number(entry.target.dataset.step)); });
}, { rootMargin: "-50% 0px -50% 0px" });
document.querySelectorAll(".step").forEach((step) => stepWatcher.observe(step));

/* ------------------------------------------------------------------------ */
/* 2. Groups and countries: how united is each one?                          */
/* ------------------------------------------------------------------------ */

function drawUnity(term) {
  const chart = $("unity-chart");
  chart.replaceChildren();
  const x = (ai) => 70 + ((ai - 0.35) / 0.65) * 630;       // Agreement Index 0.35..1 -> 70..700 px
  const lanes = [
    { title: "Political groups", y: 105, colour: BLUE, rows: D.unity.groups, name: groupName, mean: D.unity.mean[term].groups },
    { title: "Countries", y: 215, colour: ORANGE, rows: D.unity.countries, name: countryName, mean: D.unity.mean[term].countries },
  ];

  // Axis
  for (let tick = 0.4; tick < 1.01; tick += 0.1) {
    chart.append(svg("line", { x1: x(tick), x2: x(tick), y1: 40, y2: 262, stroke: LINE }),
                 svg("text", { x: x(tick), y: 280, "text-anchor": "middle", "font-size": 13, fill: SOFT }, tick.toFixed(1)));
  }
  chart.append(svg("text", { x: 700, y: 298, "text-anchor": "end", "font-size": 13, fill: SOFT },
    "Agreement Index: 1 = everyone votes the same"));

  for (const lane of lanes) {
    const rows = lane.rows.filter((r) => r.term === Number(term)).sort((a, b) => a.ai - b.ai);
    chart.append(svg("text", { x: 70, y: lane.y - 48, "font-size": 15, "font-weight": 700 }, lane.title));
    // The average of the lane
    chart.append(svg("line", { x1: x(lane.mean), x2: x(lane.mean), y1: lane.y - 30, y2: lane.y + 30, stroke: lane.colour, "stroke-width": 2, "stroke-dasharray": "4 4" }),
                 svg("text", { x: x(lane.mean), y: lane.y + 45, "text-anchor": "middle", "font-size": 13, fill: SOFT }, `average ${lane.mean.toFixed(2)}`));
    rows.forEach((row, i) => {
      const isGroup = lane.name === groupName;
      const dot = svg("circle", {
        cx: x(row.ai), cy: lane.y + [-13, 0, 13][i % 3],                     // spread on 3 lines, so dots do not hide each other
        r: isGroup ? 9 : 7, fill: isGroup ? GROUP_COLOUR[row.code] : lane.colour,
        opacity: isGroup ? 1 : 0.8, stroke: "#fff", "stroke-width": 2,
      });
      tip(dot, lane.name(row.code), [`Agreement Index ${row.ai.toFixed(2)}`, `over ${row.votes} votes, ${TERM_NAME[term]}`]);
      chart.append(dot);
    });
    // Name the least and the most united of the lane
    for (const [row, anchor, shift] of [[rows[0], "end", -14], [rows[rows.length - 1], "start", 14]]) {
      chart.append(svg("text", { x: x(row.ai) + shift, y: lane.y - 24, "text-anchor": anchor, "font-size": 13 }, lane.name(row.code)));
    }
  }
  const m = D.unity.mean[term];
  $("unity-reading").textContent = `${TERM_NAME[term]}: the average group scores ${m.groups.toFixed(2)}, the average country ${m.countries.toFixed(2)}. ` +
    "Point at a dot to see which group or country it is.";
}
toggle("unity-term", Object.entries(TERM_NAME).map(([t, name]) => [t, name]), "10", drawUnity);
drawUnity("10");

/* ------------------------------------------------------------------------ */
/* 3. Coalitions: the map of MEPs                                            */
/* ------------------------------------------------------------------------ */

const COALITION_COLOUR = { 9: ["#257de0", "#00b894"], 10: ["#257de0", "#f47230", "#00b894"] };
const mapState = { term: "10", colour: "group", country: "" };

function drawMap() {
  const chart = $("map-chart");
  chart.replaceChildren();
  const meps = D.map[mapState.term];
  const names = D.coalitions[mapState.term];
  // One scale for both axes, so distances on screen are the real distances
  const xs = meps.map((m) => m.x), ys = meps.map((m) => m.y);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const scale = Math.min(660 / (maxX - minX), 440 / (maxY - minY));
  const px = (m) => 360 + (m.x - (minX + maxX) / 2) * scale;
  const py = (m) => 250 - (m.y - (minY + maxY) / 2) * scale;
  const colourOf = (m) => (mapState.colour === "group" ? GROUP_COLOUR[m.g] : COALITION_COLOUR[mapState.term][m.k]);

  const chosen = (m) => !mapState.country || m.c === mapState.country;
  // Draw the faded dots first, so the chosen country is on top
  for (const m of [...meps].sort((a, b) => chosen(a) - chosen(b))) {
    const dot = svg("circle", {
      cx: px(m).toFixed(1), cy: py(m).toFixed(1), r: chosen(m) ? 5 : 3.5,
      fill: chosen(m) ? colourOf(m) : "#d8d2c2", opacity: chosen(m) ? 0.85 : 0.5, stroke: "#fff", "stroke-width": 0.8,
    });
    tip(dot, m.n, [`${groupName(m.g)}, ${countryName(m.c)}`, `Coalition: ${names[m.k]}`]);
    chart.append(dot);
  }

  // Legend and one sentence of reading
  const shown = meps.filter(chosen);
  const legend = $("map-legend");
  legend.replaceChildren();
  if (mapState.colour === "group") {
    GROUP_ORDER.filter((g) => shown.some((m) => m.g === g))
      .forEach((g) => legend.append(legendItem(GROUP_COLOUR[g], `${groupName(g)} ${count(shown, (m) => m.g === g)}`)));
  } else {
    names.forEach((name, k) => legend.append(legendItem(COALITION_COLOUR[mapState.term][k], `${name} ${count(shown, (m) => m.k === k)}`)));
  }
  const split = names.map((name, k) => `${count(shown, (m) => m.k === k)} in "${name}"`).join(", ");
  $("map-reading").textContent = mapState.country
    ? `${countryName(mapState.country)}, ${TERM_NAME[mapState.term]}: ${shown.length} MEPs on the map, ${split}.`
    : `${TERM_NAME[mapState.term]}: ${meps.length} MEPs, ${names.length} coalitions: ${split}.`;
}

toggle("map-term", Object.entries(TERM_NAME), "10", (term) => { mapState.term = term; drawMap(); });
toggle("map-colour", [["group", "Colour by group"], ["coalition", "Colour by coalition"]], "group", (c) => { mapState.colour = c; drawMap(); });
const countriesSorted = Object.keys(D.countries).sort((a, b) => countryName(a).localeCompare(countryName(b)));
$("map-country").append(html("option", "All countries", { value: "" }),
  ...countriesSorted.map((code) => html("option", countryName(code), { value: code })));
$("map-country").addEventListener("change", (event) => { mapState.country = event.target.value; drawMap(); });
drawMap();

/* ------------------------------------------------------------------------ */
/* 4. After Ukraine: the timeline, then one country at a time                */
/* ------------------------------------------------------------------------ */

function drawTimeline() {
  const chart = $("timeline-chart");
  const start = Date.UTC(2019, 6, 1), end = Date.UTC(2027, 0, 1);
  const x = (time) => 50 + ((time - start) / (end - start)) * 650;
  const y = (ai) => 240 - ((ai - 0.4) / 0.6) * 200;
  const middle = (half) => Date.UTC(Number(half.slice(0, 4)), half.endsWith("1") ? 3 : 9, 1);   // middle of the half-year

  for (const tick of [0.4, 0.6, 0.8, 1]) {
    chart.append(svg("line", { x1: 50, x2: 700, y1: y(tick), y2: y(tick), stroke: LINE }),
                 svg("text", { x: 42, y: y(tick) + 4, "text-anchor": "end", "font-size": 13, fill: SOFT }, tick.toFixed(1)));
  }
  for (let year = 2020; year <= 2026; year++) {
    chart.append(svg("text", { x: x(Date.UTC(year, 6, 1)), y: 312, "text-anchor": "middle", "font-size": 13, fill: SOFT }, year));
  }
  // The two events of our story
  for (const [date, label] of [[Date.UTC(2022, 1, 24), "Russia invades Ukraine"], [Date.UTC(2024, 5, 9), "EU election"]]) {
    chart.append(svg("line", { x1: x(date), x2: x(date), y1: 22, y2: 290, stroke: INK, "stroke-width": 1.5, "stroke-dasharray": label === "EU election" ? "5 4" : "" }),
                 svg("text", { x: x(date) + 6, y: 20, "font-size": 13, "font-weight": 700 }, label));
  }
  // Number of votes per half-year: small grey bars at the bottom
  const most = Math.max(...D.timeline.map((h) => h.votes));
  for (const h of D.timeline) {
    const height = (h.votes / most) * 36;
    chart.append(svg("rect", { x: x(middle(h.half)) - 14, y: 290 - height, width: 28, height, fill: "#e6dfcd", rx: 3 }));
  }
  chart.append(svg("text", { x: x(Date.UTC(2025, 3, 1)), y: 276, "text-anchor": "middle", "font-size": 12, fill: SOFT }, "grey bars: number of votes"));

  const enough = D.timeline.filter((h) => h.votes >= 5);
  for (const [key, colour, name] of [["group_ai", BLUE, "Political groups"], ["country_ai", ORANGE, "Countries"]]) {
    // A line only between two half-years that follow each other (so empty periods leave a gap)
    enough.forEach((h, i) => {
      const next = enough[i + 1];
      if (next && middle(next.half) - middle(h.half) < 200 * 864e5) {
        chart.append(svg("line", { x1: x(middle(h.half)), y1: y(h[key]), x2: x(middle(next.half)), y2: y(next[key]), stroke: colour, "stroke-width": 2.5 }));
      }
    });
    for (const h of enough) {
      const cx = x(middle(h.half));
      chart.append(svg("line", { x1: cx, x2: cx, y1: y(h[key + "_lo"]), y2: y(h[key + "_hi"]), stroke: colour, "stroke-width": 1.5 }));
      const dot = svg("circle", { cx, cy: y(h[key]), r: 6, fill: colour, stroke: "#fff", "stroke-width": 2 });
      tip(dot, `${h.half.slice(0, 4)}, ${h.half.endsWith("1") ? "January to June" : "July to December"}`,
        [`Groups ${h.group_ai.toFixed(2)}, countries ${h.country_ai.toFixed(2)}`, `${h.votes} votes`]);
      chart.append(dot);
    }
    const last = enough[enough.length - 1];      // the name of the line, next to its last point
    chart.append(svg("text", { x: 704, y: y(last[key]) + (key === "group_ai" ? -16 : 26), "text-anchor": "end", "font-size": 13, "font-weight": 700, fill: colour }, name));
  }
}
drawTimeline();

const PERIOD_NAME = { before: ["Before the invasion", "2019 to Feb 2022"], after: ["After the invasion", "Feb 2022 to 2024"], term10: ["New Parliament", "2024 to now"] };
const PERIOD_WORDS = { before: "before the invasion", after: "after it", term10: "in the new Parliament" };
const breaksOf = (code, period) => D.breaks.countries.find((r) => r.code === code && r.period === period);
const withCountry = (row) => (row.types.country_only || 0) + (row.types.party_and_country || 0);

function drawCountry(code) {
  const chart = $("country-chart");
  chart.replaceChildren();
  const periods = Object.keys(PERIOD_NAME);
  // The chosen country, and all the other countries together
  const rows = periods.map((period) => {
    const mine = breaksOf(code, period);
    const others = D.breaks.countries.filter((r) => r.period === period && r.code !== code);
    return { period, mine, rest: { judged: sum(others.map((r) => r.judged)), breaks: sum(others.map((r) => r.breaks)) } };
  });
  const rate = (r) => (r && r.judged ? r.breaks / r.judged : 0);
  const top = Math.max(0.08, ...rows.flatMap((r) => [rate(r.mine), rate(r.rest)])) * 1.2;
  const y = (share) => 190 - (share / top) * 150;

  rows.forEach((row, i) => {
    const centre = 150 + i * 215;
    for (const [who, offset, colour] of [[row.mine, -34, "#c8323c"], [row.rest, 34, "#cfc8b6"]]) {
      if (!who) {
        chart.append(svg("text", { x: centre + offset, y: 180, "text-anchor": "middle", "font-size": 12, fill: SOFT }, "no MEPs"));
        continue;
      }
      chart.append(svg("rect", { x: centre + offset - 30, y: y(rate(who)), width: 60, height: 190 - y(rate(who)), fill: colour, rx: 6 }),
                   svg("text", { x: centre + offset, y: y(rate(who)) - 7, "text-anchor": "middle", "font-size": 14, "font-weight": 700 }, percent(rate(who), 1)));
    }
    chart.append(svg("text", { x: centre, y: 212, "text-anchor": "middle", "font-size": 14, "font-weight": 700 }, PERIOD_NAME[row.period][0]),
                 svg("text", { x: centre, y: 230, "text-anchor": "middle", "font-size": 12.5, fill: SOFT }, PERIOD_NAME[row.period][1]));
  });
  chart.append(svg("line", { x1: 40, x2: 690, y1: 190, y2: 190, stroke: INK }),
               svg("rect", { x: 40, y: 8, width: 14, height: 14, fill: "#c8323c", rx: 3 }),
               svg("text", { x: 60, y: 20, "font-size": 13 }, `MEPs of ${countryName(code)}`),
               svg("rect", { x: 250, y: 8, width: 14, height: 14, fill: "#cfc8b6", rx: 3 }),
               svg("text", { x: 270, y: 20, "font-size": 13 }, "MEPs of all other countries"));

  // One sentence, with a warning when there are few votes
  const parts = rows.filter((r) => r.mine).map((r) => `${percent(rate(r.mine), 1)} of their votes ${PERIOD_WORDS[r.period]}`);
  const after = rows.find((r) => r.period === "after").mine;
  let text = `MEPs of ${countryName(code)} voted differently from their group on ${parts.join(", ")}.`;
  if (after && after.breaks) text += ` After the invasion, ${percent(withCountry(after) / after.breaks)} of those breaks sided with the rest of their country.`;
  const thin = rows.filter((r) => r.mine && r.mine.judged < 500);
  if (thin.length) text += ` Careful: few votes in ${thin.length === 1 ? "one period" : "some periods"} (${thin.map((r) => r.mine.judged).join(", ")} MEP votes).`;
  $("country-reading").textContent = text;
}
$("country-pick").append(...countriesSorted.filter((code) => D.breaks.countries.some((r) => r.code === code))
  .map((code) => html("option", countryName(code), { value: code })));
$("country-pick").value = "POL";
$("country-pick").addEventListener("change", (event) => drawCountry(event.target.value));
drawCountry("POL");

/* ------------------------------------------------------------------------ */
/* 5. Predict: who wrote the amendment?                                      */
/* ------------------------------------------------------------------------ */

const predictState = { term: 10, author: "EPP" };
const authorName = (code) => (code === "COMMITTEE" ? "a committee" : groupName(code));

function drawPredict() {
  const { term } = predictState;
  const available = D.amendments.pass.filter((r) => r.term === term);
  const order = ["COMMITTEE", ...GROUP_ORDER].filter((code) => available.some((r) => r.author === code));
  if (!order.includes(predictState.author)) predictState.author = order[0];
  const author = predictState.author;

  // The author buttons
  const box = $("predict-authors");
  box.replaceChildren();
  for (const code of order) {
    const button = html("button", "", { type: "button", "aria-pressed": String(code === author) });
    if (code !== "COMMITTEE") button.append(swatch(GROUP_COLOUR[code]));
    button.append(code === "COMMITTEE" ? "A committee" : groupName(code));
    button.addEventListener("click", () => { predictState.author = code; drawPredict(); });
    box.append(button);
  }

  // The verdict: how many of this author's amendments were adopted
  const row = available.find((r) => r.author === author);
  const verdict = $("predict-verdict");
  verdict.replaceChildren(html("span", percent(row.adopted / row.n), { class: "figure" }),
    html("span", `of the ${row.n.toLocaleString("en-GB")} amendments written by ${authorName(author)} were adopted (${row.adopted}).`, { class: "words" }));

  // Who backed them: one bar per group
  const backing = D.amendments.backing.filter((r) => r.term === term && r.author === author)
    .sort((a, b) => GROUP_ORDER.indexOf(a.group) - GROUP_ORDER.indexOf(b.group));
  const chart = $("predict-chart");
  chart.replaceChildren();
  chart.setAttribute("viewBox", `0 0 720 ${backing.length * 32 + 30}`);
  chart.append(svg("text", { x: 150, y: 14, "font-size": 13, fill: SOFT }, "How often each group voted for these amendments"));
  backing.forEach((r, i) => {
    const y = 26 + i * 32, share = r.for / r.n;
    chart.append(svg("text", { x: 140, y: y + 16, "text-anchor": "end", "font-size": 14, "font-weight": r.group === author ? 700 : 400 },
                   groupName(r.group) + (r.group === author ? " (author)" : "")),
                 svg("rect", { x: 150, y, width: 440, height: 22, fill: "#f1ecdf", rx: 6 }),
                 svg("rect", { x: 150, y, width: Math.max(2, 440 * share), height: 22, fill: GROUP_COLOUR[r.group], rx: 6 }),
                 svg("text", { x: 600, y: y + 16, "font-size": 14 }, `${percent(share)} of ${r.n}`));
  });
  $("predict-reading").textContent = "A group \"votes for\" an amendment when most of its MEPs present vote for it. " +
    "Votes where a group had no clear position (a tie) are skipped. Amendments with exactly one author group, or written by a committee.";
}
toggle("predict-term", [[10, "2024–now"], [9, "January to July 2024"]], 10, (term) => { predictState.term = term; drawPredict(); });
drawPredict();

// The table of scores (from notebook 50_forecast)
(function drawScores() {
  const table = $("predict-scores");
  const models = ["baseline (always the majority)", "decision tree (depth 3)", "logistic regression"];
  const what = { "(a) amendment passes": "Does it pass?", "(b) a group backs it": "Does a given group vote for it?" };
  const head = html("tr");
  head.append(html("th", "We predict"), html("th", "Tested on", { class: "num" }),
    html("th", "Always the majority", { class: "num" }), html("th", "Decision tree", { class: "num" }), html("th", "Logistic regression", { class: "num" }));
  table.append(head);
  for (const target of Object.keys(what)) {
    for (const subset of ["all amendments", "migration amendments"]) {
      const rows = D.amendments.scores.filter((s) => s.target === target && s.subset === subset);
      const line = html("tr");
      line.append(html("td", `${what[target]} ${subset === "all amendments" ? "(all topics)" : "(migration only)"}`),
        html("td", rows[0].n.toLocaleString("en-GB"), { class: "num" }),
        ...models.map((m) => html("td", rows.find((s) => s.model === m).macro_f1.toFixed(2), { class: "num" })));
      table.append(line);
    }
  }
})();

/* ------------------------------------------------------------------------ */
/* 6. Every vote: search, then see how groups and countries voted            */
/* ------------------------------------------------------------------------ */

const KIND_NAME = { final: "final vote", amendment: "amendment", part: "vote on part of a text" };
const voteState = { query: "", kind: "all", id: null };
const shortDate = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });

function drawVoteList() {
  const words = voteState.query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = D.votes.filter((v) => (voteState.kind === "all" || v.kind === voteState.kind)
    && words.every((w) => v.title.toLowerCase().includes(w)));
  const list = $("vote-list");
  list.replaceChildren();
  if (!matches.length) {
    list.append(html("li", "No vote matches. Try a shorter word, like asylum or border.", { class: "empty" }));
    return;
  }
  for (const v of matches.slice(0, 80)) {
    const button = html("button", "", { type: "button", "aria-current": String(v.id === voteState.id) });
    button.append(html("span", v.title),
      html("span", `${shortDate(v.date)}, ${KIND_NAME[v.kind]}, ${v.counts[0]} for and ${v.counts[1]} against`, { class: "meta" }));
    button.addEventListener("click", () => { voteState.id = v.id; drawVoteList(); drawVote(v); });
    const item = html("li");
    item.append(button);
    list.append(item);
  }
  if (matches.length > 80) list.append(html("li", `Showing the 80 newest of ${matches.length} votes. Type more to narrow down.`, { class: "empty" }));
}

function drawVote(v) {
  const box = $("vote-detail");
  box.replaceChildren(html("h3", v.title));

  const pills = html("div", "", { class: "pills" });
  const facts = [shortDate(v.date), KIND_NAME[v.kind], v.result ? v.result.toLowerCase() : null,
    ...["F", "A", "0", "-"].map((code, i) => `${CHOICE[code].label} ${v.counts[i]}`),
    `unity of groups ${v.group_ai.toFixed(2)}`, `unity of countries ${v.country_ai.toFixed(2)}`];
  facts.filter(Boolean).forEach((fact) => pills.append(html("span", fact, { class: "pill" })));
  box.append(pills);

  // One stacked bar per group: for, against, abstain, absent
  const groups = GROUP_ORDER.filter((g) => v.groups[g]);
  const chart = svg("svg", { viewBox: `0 0 520 ${groups.length * 30 + 4}`, role: "img", "aria-label": "How each political group voted" });
  groups.forEach((g, i) => {
    const y = 4 + i * 30, total = sum(v.groups[g]);
    chart.append(svg("text", { x: 96, y: y + 16, "text-anchor": "end", "font-size": 13.5 }, groupName(g)));
    let left = 104;
    v.groups[g].forEach((n, k) => {
      const width = (n / total) * 300;
      if (n) chart.append(svg("rect", { x: left, y, width, height: 22, fill: CHOICE_ORDERED[k].colour }));
      left += width;
    });
    chart.append(svg("text", { x: 412, y: y + 16, "font-size": 12.5, fill: SOFT }, `${v.groups[g][0]} for, ${v.groups[g][1]} against`));
  });
  box.append(chart);

  const legend = html("div", "", { class: "legend" });
  legend.append(...CHOICE_ORDERED.map((c) => legendItem(c.colour, c.label)));
  box.append(legend);

  // One small bar per country, from the most "for" to the least
  box.append(html("h3", "By country"));
  const grid = html("div", "", { class: "country-grid" });
  const share = (code) => v.countries[code][0] / Math.max(1, sum(v.countries[code].slice(0, 3)));
  for (const code of Object.keys(v.countries).sort((a, b) => share(b) - share(a))) {
    const cell = html("div", countryName(code), { title: `${v.countries[code][0]} for, ${v.countries[code][1]} against, ${v.countries[code][2]} abstain, ${v.countries[code][3]} absent` });
    const bar = html("div", "", { class: "bar" });
    v.countries[code].forEach((n, k) => {
      const piece = html("i");
      piece.style.width = percent(n / sum(v.countries[code]), 1);
      piece.style.background = CHOICE_ORDERED[k].colour;
      bar.append(piece);
    });
    cell.append(bar);
    grid.append(cell);
  }
  box.append(grid);

  const link = html("a", "Open this vote on HowTheyVote.eu", { href: `https://howtheyvote.eu/votes/${v.id}`, target: "_blank", rel: "noopener" });
  const paragraph = html("p");
  paragraph.append(link);
  box.append(paragraph);
}
// The four choices in the order of the counts in data.js: for, against, abstain, absent
const CHOICE_ORDERED = [CHOICE.F, CHOICE.A, CHOICE[0], CHOICE["-"]];

$("vote-search").addEventListener("input", (event) => { voteState.query = event.target.value; drawVoteList(); });
toggle("vote-kind", [["all", "All"], ["final", "Final votes"], ["amendment", "Amendments"]], "all", (kind) => { voteState.kind = kind; drawVoteList(); });
// Start on the Asylum Pact vote of the tour
voteState.id = pact.vote.id;
drawVoteList();
drawVote(D.votes.find((v) => v.id === pact.vote.id));

/* ------------------------------------------------------------------------ */
/* The menu at the top shows where the reader is                             */
/* ------------------------------------------------------------------------ */
const menuWatcher = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    document.querySelectorAll(".topbar nav a").forEach((a) => a.classList.toggle("here", a.getAttribute("href") === "#" + entry.target.id));
  });
}, { rootMargin: "-40% 0px -55% 0px" });
document.querySelectorAll("main section[id]").forEach((section) => menuWatcher.observe(section));
