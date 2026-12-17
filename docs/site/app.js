/* Group or country? The code of docs/index.html.

   All numbers come from window.DATA (docs/site/data.js, written by
   src/export_site.py). This file only draws them: plain JavaScript and SVG,
   no library, so every line can be read and explained.

   Parts:  0. helpers   1. the tour (map, hemicycle...)   2. groups and countries
           3. who votes like whom   4. after Ukraine   5. amendments   6. every vote
           7. the visitor's country, the menu, the window size

   The visitor's country (`home`) runs through the whole page: every chart shows
   its MEPs in gold. setHome() in part 7 changes it everywhere at once.          */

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

/** The Agreement Index as a number of people: of 100 MEPs who voted, how many made the same choice.
    index = (biggest side - half of the others) / all, so biggest side / all = (2 * index + 1) / 3. */
const same = (index) => (100 * (2 * index + 1)) / 3;
const people = (index) => Math.round(same(index));

/** Draw at the real size of the screen: 1 unit = 1 pixel, so the text of a chart is never tiny on a phone. */
function canvas(id, height) {
  const chart = $(id);
  const width = Math.max(280, Math.round(chart.clientWidth || chart.parentNode.clientWidth));
  chart.setAttribute("viewBox", `0 0 ${width} ${height}`);
  chart.replaceChildren();
  return [chart, width];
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

/** A table from a header row and body rows. Every column but the first holds numbers. */
function fillTable(id, head, rows) {
  const line = (tag, cells) => {
    const tr = html("tr");
    cells.forEach((cell, i) => tr.append(html(i ? tag : "th", String(cell), i ? { class: "num" } : { scope: tag === "th" ? "col" : "row" })));
    return tr;
  };
  $(id).replaceChildren(line("th", head), ...rows.map((row) => line("td", row)));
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
const inText = (code) => (["NLD", "GBR"].includes(code) ? "the " : "") + countryName(code);      // "the Netherlands"

// The groups in plain words: full name, and where they stand
const GROUP_PLAIN = {
  GUE_NGL: ["The Left", "left"], GREEN_EFA: ["Greens / European Free Alliance", "greens and regional parties"],
  SD: ["Socialists and Democrats", "centre-left"], RENEW: ["Renew Europe", "liberals, centre"],
  EPP: ["European People's Party", "centre-right"], ECR: ["European Conservatives and Reformists", "conservatives, right"],
  ID: ["Identity and Democracy", "nationalist right, until 2024"], PFE: ["Patriots for Europe", "nationalist right, since 2024"],
  ESN: ["Europe of Sovereign Nations", "nationalist right, since 2024"], NI: ["No group", "sit on their own"],
};
const groupLine = (code) => (code === "NI" ? "No political group" : `${groupName(code)} (${GROUP_PLAIN[code][1].split(",")[0]})`);

const atStart = (code) => inText(code).replace(/^t/, "T");     // "The Netherlands" at the start of a sentence

let home = "";      // the country the visitor picked, "" at the start

const CHOICE = {   // how one MEP voted (short codes of data.js)
  F: { label: "yes", colour: "#138a72" }, A: { label: "no", colour: "#d2552d" },
  0: { label: "abstained", colour: "#8d8d8d" }, "-": { label: "not there", colour: "#e3dccb" },
};
const TERM_NAME = { 9: "2019–2024", 10: "2024–now" };
const INK = "#18213d", SOFT = "#5d6479", LINE = "#ddd5c3", BLUE = "#257de0", ORANGE = "#f47230";
const NAVY = "#0b1f4f", GOLD = "#e3b41e";       // the colours of the EU flag, as in the storytelling deck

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
fill("smallest", `${smallest.map(countryName).sort().join(", ").replace(/, ([^,]*)$/, " and $1")} have ${fewest} each`);
fill("pact-date", niceDate(pact.vote.date));
fill("pact-title", pact.vote.title.toLowerCase());
fill("pact-breaks", `${pactBreaks} MEPs`);
fill("epp-for", `${count(eppVoted, (s) => s.p === "F")} of the ${eppVoted.length} who voted`);
fill("pl-epp-against", `${count(polishEpp, (s) => s.p === "A")} of the ${polishEpp.length} who voted`);
fill("n-votes", D.counts.votes);
fill("release", niceDate(D.release));
fill("all-votes", D.totals.votes.toLocaleString("en-GB"));
fill("all-mep-votes", (D.totals.mep_votes / 1e6).toFixed(1) + " million");
fill("same-groups", people(D.unity.mean[10].groups));
fill("same-countries", people(D.unity.mean[10].countries));
fill("ai-groups", D.unity.mean[10].groups.toFixed(2));
fill("ai-countries", D.unity.mean[10].countries.toFixed(2));
fill("year-after", D.invasion.year.votes[1]);

const outOf100 = (share) => Math.round(100 * share);
const year = D.invasion.year;
const score = (target, subset, model) => outOf100(D.amendments.scores.find((r) =>
  r.target.startsWith(target) && r.subset.startsWith(subset) && r.model.startsWith(model)).accuracy);
fill("answer-1", `Mostly their political family. Of 100 MEPs in the same group, ${people(D.unity.mean[10].groups)} vote the same way. Of 100 from the same country, ${people(D.unity.mean[10].countries)} do.`);
fill("answer-2", `The Parliament splits into ${D.coalitions[10].length} blocks: the left and centre, the EPP, and the right. The blocks follow the political families, not the borders.`);
fill("answer-3", `For a year, yes, a little. MEPs of the same country went from ${people(year.countries[0])} to ${people(year.countries[1])} out of 100 voting alike. Then it faded.`);
fill("answer-4", `Often. Tell our model who wrote a change to a text, and it finds which groups will support it ${score("(b)", "all", "logistic")} times out of 100.`);
fill("model-words", `Partly. We asked two questions. Which groups will support an amendment? One simple model (a logistic regression) is right ${score("(b)", "all", "logistic")} times out of 100, against ${score("(b)", "all", "baseline")} if you always give the same answer. ` +
  `Will it pass? Another one (a decision tree) is right ${score("(a)", "all", "decision")} times out of 100, against ${score("(a)", "all", "baseline")} if you always say no. On migration alone, that second model does no better than always saying no: ${score("(a)", "migration", "decision")} against ${score("(a)", "migration", "baseline")}.`);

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
    const code = D.iso2[country.iso];
    const shape = svg("path", { d: country.d, class: "member", fill: shade(seats / most), "data-code": code });
    tip(shape, country.name, [`${seats} MEPs`, "Click to make it your country"]);
    shape.addEventListener("click", () => setHome(code));
    view.append(shape);
  }
  for (const country of map.eu) {            // write the number on the countries large enough to hold it
    const seats = seatsPerCountry[D.iso2[country.iso]] || 0;
    if (seats >= 15) view.append(svg("text", { x: country.cx, y: country.cy + 7, fill: seats / most > 0.4 ? "#fff" : NAVY, "data-code": D.iso2[country.iso] }, seats));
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
    { x: 180, title: "The family wins", subtitle: "circles together, squares together",
      sides: [[["circle", 1], ["circle", 2], ["circle", 1], ["circle", 2]], [["square", 1], ["square", 2], ["square", 1], ["square", 2]]] },
    { x: 540, title: "The country wins", subtitle: "gold together, blue together",
      sides: [[["circle", 1], ["square", 1], ["circle", 1], ["square", 1]], [["circle", 2], ["square", 2], ["circle", 2], ["square", 2]]] },
  ];
  for (const panel of panels) {
    view.append(svg("text", { x: panel.x, y: 44, "text-anchor": "middle", "font-size": 22, "font-weight": 700, fill: NAVY }, panel.title),
                svg("text", { x: panel.x, y: 70, "text-anchor": "middle", "font-size": 17, "font-style": "italic", fill: "#003399", style: "font-family: var(--display)" }, panel.subtitle));
    panel.sides.forEach((tokens, side) => {
      const centre = panel.x + (side === 0 ? -78 : 78), choice = side === 0 ? CHOICE.F : CHOICE.A;
      view.append(svg("rect", { x: centre - 58, y: 112, width: 116, height: 116, rx: 18, fill: "none", stroke: choice.colour, "stroke-width": 3 }),
                  svg("text", { x: centre, y: 254, "text-anchor": "middle", "font-size": 14, "font-weight": 700, fill: choice.colour }, choice === CHOICE.F ? "said yes" : "said no"));
      tokens.forEach(([group, country], i) => view.append(token(centre + (i % 2 ? 25 : -25), 170 + (i < 2 ? -25 : 25), group, country)));
    });
  }
  view.append(svg("line", { x1: 360, x2: 360, y1: 30, y2: 270, stroke: LINE, "stroke-width": 2 }));
  // Legend
  view.append(svg("circle", { cx: 150, cy: 318, r: 9, fill: SOFT }), svg("rect", { x: 166, y: 309, width: 18, height: 18, rx: 3, fill: SOFT }),
              svg("text", { x: 194, y: 323, "font-size": 14, fill: INK }, "shape: political group"),
              svg("circle", { cx: 400, cy: 318, r: 9, fill: GOLD }), svg("circle", { cx: 424, cy: 318, r: 9, fill: NAVY }),
              svg("text", { x: 442, y: 323, "font-size": 14, fill: INK }, "colour: country"));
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
    tip(circle, seat.n, [countryName(seat.c), groupLine(seat.g),
      which === pact && myVote ? seat.p === "-" ? "Was not there" : `Vote: ${CHOICE[seat.p].label}` : ""].filter(Boolean));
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
const star = () => (home && seatsPerCountry[home] ? home : biggest);       // the country in gold: the visitor's, or the largest
const STEPS = [
  { view: "view-map", caption: "The number on a country is how many members it sends to the Parliament. The darker, the more." },
  { view: "view-law", caption: "How most EU laws are made, simplified." },
  { seating: now, number: now.seats.length, label: "MEPs",
    caption: `The Parliament on ${niceDate(now.vote.date)}, the newest final vote in our data.`,
    paint: (s) => ({ fill: s.c === star() ? GOLD : NEUTRAL, ring: s.c === star() }) },
  { seating: now, number: realGroups.size, label: "political groups",
    caption: () => `The ringed seats are the MEPs of ${inText(star())}.`,
    paint: (s) => ({ fill: GROUP_COLOUR[s.g], opacity: s.c === star() ? 1 : 0.55, ring: s.c === star() }) },
  { seating: now, number: "", label: "",
    caption: "The bright seat is the person on the card. Click another seat to meet someone else.",
    paint: (s) => ({ fill: GROUP_COLOUR[s.g], opacity: s === chosenMep ? 1 : 0.3, ring: s === chosenMep, big: s === chosenMep }) },
  { seating: pact, number: () => (myVote ? `${pact.vote.for} to ${pact.vote.against}` : "?"),
    label: () => (myVote ? pactPassed ? "the law passed" : "the law was rejected" : "your turn"),
    caption: `The Parliament of ${niceDate(pact.vote.date)}: ${pact.seats.length} MEPs, before the 2024 election.`,
    paint: (s) => ({ fill: myVote ? CHOICE[s.p].colour : NEUTRAL }) },
  { view: "view-patterns", caption: "Two invented examples, to show the idea. Not real data." },
  { seating: pact, number: pactBreaks, label: "went against their group",
    caption: "Green said yes, red said no, grey abstained.",
    paint: (s) => ({ fill: CHOICE[s.p].colour, opacity: s.b ? 1 : 0.2, ring: s.b }) },
  { seating: pact, number: `${count(polishEpp, (s) => s.p === "A")} of ${polishEpp.length}`, label: "Polish EPP members said no",
    caption: `The bright seats are the ${count(pact.seats, (s) => s.c === "POL")} MEPs of Poland. Green said yes, red said no.`,
    paint: (s) => ({ fill: CHOICE[s.p].colour, opacity: s.c === "POL" ? 1 : 0.16, ring: s.c === "POL" }) },
];

function showStep(index, reveal = false) {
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
    if (reveal) circle.style.transitionDelay = `${i * 1.6}ms`;     // the votes come in, from the left of the room to the right
    circle.setAttribute("fill", look.fill);
    circle.setAttribute("opacity", look.opacity ?? 1);
    circle.setAttribute("r", look.big ? 11 : 5.6);
    if (look.big) room.append(circle);                             // on top of its neighbours
    circle.setAttribute("stroke", look.ring ? NAVY : "none");
    circle.setAttribute("stroke-width", look.ring ? 1.6 : 0);
  });
  if (reveal) setTimeout(() => circles.forEach((circle) => { circle.style.transitionDelay = ""; }), 2000);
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
  $("id-group").textContent = groupLine(seat.g);
  if (current === 4) showStep(4);                                  // move the bright seat
}
$("id-random").addEventListener("click", () => {
  const pool = now.seats.filter((s) => s !== chosenMep && (!home || !seatsPerCountry[home] || s.c === home));
  showMep(pool[Math.floor(Math.random() * pool.length)]);
});
showMep(chosenMep);

/* ---- 1e. The ballot: the visitor votes, then sees the real result --------- */
function castVote(choice) {
  myVote = choice;
  const ballot = $("ballot");
  ballot.classList.toggle("voted", choice !== "skip");
  ballot.querySelectorAll("button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.vote === choice)));
  $("ballot-skip-line").hidden = true;
  drawSeats(pact);                                                 // so the seat tooltips now show each vote
  if (current === 5) showStep(5, true);                            // true: the seats light up from left to right
  writeResult();
  $("legend-vote").hidden = false;
}

/** The result in words: the visitor's choice, the law, then the visitor's country. */
function writeResult() {
  if (!myVote) return;
  const { for: yes, against: no, abstain, absent } = pact.vote;
  const like = { F: `You said yes, like ${yes} MEPs. `, A: `You said no, like ${no} MEPs. `, 0: `You abstained, like ${abstain} MEPs. `, skip: "" };
  const lines = [html("p", like[myVote] + `The law ${pactPassed ? "passed" : "was rejected"}, ${yes} to ${no}.`, { class: "result-main" })];
  const mine = pact.seats.filter((s) => s.c === home);
  if (mine.length) {
    lines.push(html("p", `Among the MEPs of ${inText(home)}: ${count(mine, (s) => s.p === "F")} yes, ${count(mine, (s) => s.p === "A")} no, ` +
      `${count(mine, (s) => s.p === "0")} abstained, ${count(mine, (s) => s.p === "-")} not there.`));
  }
  lines.push(html("p", `${absent} MEPs were not there that day. We never count an absence as an opinion.`, { class: "hint" }));
  $("ballot-result").replaceChildren(...lines);
}
$("ballot").querySelectorAll("button").forEach((b) => b.addEventListener("click", () => castVote(b.dataset.vote)));
$("ballot-skip").addEventListener("click", () => castVote("skip"));

// Legends inside the steps
for (const g of GROUP_ORDER.filter((code) => now.seats.some((s) => s.g === code))) {
  const term = html("dt");
  term.append(swatch(GROUP_COLOUR[g]), groupName(g));
  const line = html("div");
  line.append(term, html("dd", GROUP_PLAIN[g][1].replace(", since 2024", "")), html("dd", count(now.seats, (s) => s.g === g), { class: "n" }));
  line.title = GROUP_PLAIN[g][0];
  $("who-groups").append(line);
}
$("legend-vote").append(...[["F", pact.vote.for], ["A", pact.vote.against], ["0", pact.vote.abstain], ["-", pact.vote.absent]]
  .map(([code, n]) => legendItem(CHOICE[code].colour, `${CHOICE[code].label} ${n}`)));

// The step that crosses the middle of the screen is the one we show
showStep(0);
const stepWatcher = new IntersectionObserver((entries) => {
  entries.forEach((entry) => { if (entry.isIntersecting) showStep(Number(entry.target.dataset.step)); });
}, { rootMargin: "-50% 0px -50% 0px" });
document.querySelectorAll(".step").forEach((step) => stepWatcher.observe(step));

/* ------------------------------------------------------------------------ */
/* 2. Groups and countries: of 100 MEPs, how many vote the same way?         */
/* ------------------------------------------------------------------------ */

let unityTerm = "10";

/** 100 little people: the first `n` vote the same way, the others do not. */
function crowd(n, colour, title, words) {
  const figure = html("figure", "", { class: "crowd" });
  const picture = svg("svg", { viewBox: "0 0 400 138", role: "img", "aria-label": `${n} of 100` });
  for (let i = 0; i < 100; i++) {
    const x = (i % 20) * 20, y = Math.floor(i / 20) * 28, alike = i < n;
    picture.append(svg("use", { href: "#person", x, y, width: 16, height: 22,
      fill: alike ? colour : "none", stroke: alike ? "none" : "#8b8775", "stroke-width": 1.3 }));
  }
  const caption = html("figcaption");
  const line = html("p", "", { class: "crowd-n" });
  line.append(html("b", n), " " + words);
  caption.append(html("p", title, { class: "crowd-title" }), line);
  figure.append(caption, picture);
  return figure;
}

function drawUnity() {
  const term = unityTerm, mean = D.unity.mean[term];
  $("unity-people").replaceChildren(
    crowd(people(mean.groups), BLUE, "100 MEPs of the same political group", "vote the same way"),
    crowd(people(mean.countries), ORANGE, "100 MEPs of the same country", "vote the same way"));

  // One dot per group, one dot per country
  const [chart, W] = canvas("unity-chart", 350);
  const rowsOf = (list) => list.filter((r) => r.term === Number(term)).sort((a, b) => a.ai - b.ai);
  const groups = rowsOf(D.unity.groups), countries = rowsOf(D.unity.countries);
  const low = 55, x = (index) => 12 + ((same(index) - low) / (100 - low)) * (W - 44);
  for (let tick = 60; tick <= 100; tick += 10) {
    const at = 12 + ((tick - low) / (100 - low)) * (W - 44);
    chart.append(svg("line", { x1: at, x2: at, y1: 18, y2: 298, stroke: LINE }),
      svg("text", { x: at, y: 320, "text-anchor": "middle", class: "soft" }, tick === 100 ? "100" : tick));
  }
  chart.append(svg("text", { x: W - 2, y: 342, "text-anchor": "end", class: "soft" }, "of 100 MEPs, how many vote the same way"));
  const lanes = [["Political groups", 84, groups, groupName, (r) => GROUP_COLOUR[r.code], 9],
                 ["Countries", 222, countries, countryName, () => ORANGE, 8]];
  for (const [title, y, rows, name, colour, r] of lanes) {
    chart.append(svg("text", { x: 12, y: y - 56, class: "strong" }, title));
    // Dots that would touch go to another line
    const ends = [-99, -99, -99, -99], shift = [0, -19, 19, -38];
    const placed = rows.map((row) => {
      const at = x(row.ai);
      let line = ends.findIndex((end) => at - end > 2 * r + 1);
      if (line < 0) line = 0;
      ends[line] = at;
      return { row, at, y: y + shift[line], mine: row.code === home };
    });
    for (const dot of placed.sort((a, b) => a.mine - b.mine)) {
      const node = svg("circle", { cx: dot.at, cy: dot.y, r: dot.mine ? r + 3 : r, fill: dot.mine ? GOLD : colour(dot.row),
        stroke: dot.mine ? NAVY : "#fffdf8", "stroke-width": 2 });
      tip(node, name(dot.row.code), [rows === groups ? GROUP_PLAIN[dot.row.code][1] : "", `${people(dot.row.ai)} of 100 vote the same way`].filter(Boolean));
      chart.append(node);
    }
    // Names: the first, the last, and the visitor's country
    const named = [rows[0], rows[rows.length - 1], rows.find((row) => row.code === home)].filter((row, i, all) => row && all.indexOf(row) === i);
    for (const row of named) {
      const dot = placed.find((d) => d.row === row), mine = row.code === home;
      const text = `${name(row.code)}, ${people(row.ai)}`;
      if (row === rows[0] && !mine && dot.at > 130) {          // room on its left: write it there
        chart.append(svg("text", { x: dot.at - r - 7, y: dot.y + 5, "text-anchor": "end", class: "halo" }, text));
        continue;
      }
      const anchor = dot.at < 80 ? "start" : dot.at > W - 80 ? "end" : "middle";
      chart.append(svg("text", { x: anchor === "start" ? dot.at - r : anchor === "end" ? Math.min(W - 2, dot.at + r) : dot.at, y: y + (mine ? 64 : 44), "text-anchor": anchor, class: mine ? "strong halo" : "halo" }, text));
    }
  }

  const mine = countries.find((r) => r.code === home);
  $("unity-reading").textContent = mine
    ? `${atStart(home)} is the gold dot: in an average vote, ${people(mine.ai)}% of its MEPs choose the same side. For the average country it is ${people(mean.countries)}%, for the average political group ${people(mean.groups)}%.`
    : home ? `${countryName(home)} had no MEPs in this Parliament.`
    : "Pick your country at the top of the page and it turns gold. Point at any dot to see its name.";
  const cells = (rows, name) => rows.slice().reverse().map((r) => [name(r.code), people(r.ai), r.ai.toFixed(2)]);
  fillTable("unity-table", ["", "Of 100, vote the same way", "Agreement Index"], [...cells(groups, groupName), ...cells(countries, countryName)]);
}
toggle("unity-term", Object.entries(TERM_NAME), unityTerm, (term) => { unityTerm = term; drawUnity(); });

/* ------------------------------------------------------------------------ */
/* 3. Who votes like whom: the map of MEPs                                   */
/* ------------------------------------------------------------------------ */

const COALITION_COLOUR = { 9: ["#257de0", "#00957a"], 10: ["#257de0", "#f47230", "#00957a"] };
const mapState = { term: "10", colour: "group", mep: null };
const median = (list) => list.slice().sort((a, b) => a - b)[Math.floor(list.length / 2)];

function drawMap() {
  const narrow = $("map-chart").parentNode.clientWidth < 560;
  const meps = D.map[mapState.term], names = D.coalitions[mapState.term];
  // One scale for both axes, so distances on screen are the real distances
  const xs = meps.map((m) => m.x), ys = meps.map((m) => m.y);
  const [minX, maxX, minY, maxY] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
  const room = $("map-chart").parentNode.clientWidth - (narrow ? 80 : 264);
  const scale = Math.min(room / (maxX - minX), 520 / (maxY - minY));
  const H = Math.round((maxY - minY) * scale + 70);
  const [chart, W] = canvas("map-chart", H);
  const px = (m) => W / 2 + (m.x - (minX + maxX) / 2) * scale;
  const py = (m) => H / 2 - (m.y - (minY + maxY) / 2) * scale;
  const byGroup = mapState.colour === "group";
  const colourOf = (m) => (byGroup ? GROUP_COLOUR[m.g] : COALITION_COLOUR[mapState.term][m.k]);
  const mine = (m) => m.c === home;
  const anyMine = meps.some(mine);

  for (const m of [...meps].sort((a, b) => mine(a) - mine(b))) {      // the visitor's country on top
    const dot = svg("circle", { cx: px(m).toFixed(1), cy: py(m).toFixed(1), r: (narrow ? 3.4 : 5) + (mine(m) ? 2 : 0),
      fill: mine(m) ? GOLD : colourOf(m), opacity: anyMine && !mine(m) ? 0.4 : 0.85,
      stroke: mine(m) ? NAVY : "#f8f4ea", "stroke-width": mine(m) ? 1.5 : 0.8, class: "dot" });
    tip(dot, m.n, [countryName(m.c), groupLine(m.g)]);
    dot.addEventListener("click", () => pickMep(m));
    chart.append(dot);
  }

  // The names next to the dots: the groups, or the coalitions
  const clusters = byGroup
    ? GROUP_ORDER.filter((g) => g !== "NI" && meps.some((m) => m.g === g)).map((g) => [groupName(g), GROUP_COLOUR[g], meps.filter((m) => m.g === g)])
    : names.map((name, k) => [name, COALITION_COLOUR[mapState.term][k], meps.filter((m) => m.k === k)]);
  const labels = clusters.map(([text, , list]) => {
    const spot = { x: median(list.map(px)), y: median(list.map(py)) };
    // Write the name beside the cluster, on the side that looks towards the middle of the map
    const right = spot.x < W * 0.62;
    const near = list.filter((m) => Math.abs(py(m) - spot.y) < 14 && Math.abs(px(m) - spot.x) < W * 0.05).map(px);
    const edge = right ? Math.max(spot.x, ...near) : Math.min(spot.x, ...near);
    return { text, right, x: edge, y: spot.y };
  }).sort((a, b) => a.y - b.y);
  labels.forEach((label, i) => {                                      // push apart names that would overlap
    for (const other of labels.slice(0, i)) {
      if (Math.abs(other.x - label.x) < 130 && label.y - other.y < 22) label.y = other.y + 22;
    }
    const gap = narrow ? 9 : 14;
    const at = label.right ? label.x + gap : label.x - gap;
    chart.append(svg("text", { x: at, y: label.y + 5, "text-anchor": label.right ? "start" : "end", class: "strong halo name" + (narrow ? " small" : "") }, label.text));
  });

  // The MEP the visitor looked for
  const found = mapState.mep && meps.includes(mapState.mep) ? mapState.mep : null;
  if (found) {
    const left = px(found) > W / 2;
    chart.append(svg("circle", { cx: px(found), cy: py(found), r: 11, fill: "none", stroke: NAVY, "stroke-width": 3 }),
      svg("text", { x: px(found) + (left ? -18 : 18), y: py(found) - 12, "text-anchor": left ? "end" : "start", class: "strong halo" }, found.n));
  }
  writeMep(found, meps);

  // One sentence of reading
  const shown = meps.filter(mine);
  const where = names.map((name, k) => [name, count(shown, (m) => m.k === k)]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]);
  const placed = new Set(shown.map((m) => m.g).filter((g) => g !== "NI")).size;
  $("map-reading").textContent = shown.length
    ? `In gold, ${shown.length === 1 ? "the only MEP" : `the ${shown.length} MEPs`} of ${inText(home)}${placed > 1 ? `: they are spread over ${placed} political groups` : ""}. The computer puts ${where.map(([name, n]) => `${n} in the block "${name}"`).join(", ").replace(/, ([^,]*)$/, " and $1")}.`
    : `${meps.length} MEPs. The computer finds ${names.length} blocks: ${names.map((name, k) => `${name} (${count(meps, (m) => m.k === k)})`).join(", ")}. Click a dot to meet the person.`;
}

/** Choose one MEP on the map, from a click or from the search box. */
function pickMep(m) { mapState.mep = m; $("map-find").value = m ? m.n : ""; drawMap(); }

/** Who is this MEP, and who sits closest to them on the map in another country? */
function writeMep(m, meps) {
  const box = $("map-mep");
  box.hidden = !m;
  if (!m) return;
  const away = (o) => (o.x - m.x) ** 2 + (o.y - m.y) ** 2;
  const twin = meps.filter((o) => o.c !== m.c).reduce((best, o) => (away(o) < away(best) ? o : best));
  const button = html("button", twin.n, { type: "button", class: "link" });
  button.addEventListener("click", () => pickMep(twin));
  const line = html("p", "Closest neighbour on this map from another country: ");
  line.append(button, `, ${countryName(twin.c)}, ${groupLine(twin.g)}${twin.g === m.g ? ". Same political group" : ""}.`);
  box.replaceChildren(html("p", m.n, { class: "id-name" }), html("p", `${countryName(m.c)}, ${groupLine(m.g)}`), line);
}

function listNames() {
  $("map-names").replaceChildren(...D.map[mapState.term].map((m) => html("option", "", { value: m.n })));
}
toggle("map-term", Object.entries(TERM_NAME), "10", (term) => {
  const before = mapState.mep;
  mapState.term = term;
  mapState.mep = before ? D.map[term].find((m) => m.n === before.n) || null : null;    // follow the same person
  listNames();
  drawMap();
});
toggle("map-colour", [["group", "Political groups"], ["coalition", "The computer's blocks"]], "group", (c) => { mapState.colour = c; drawMap(); });
$("map-find").addEventListener("input", (event) => {
  const text = event.target.value.trim().toLowerCase();
  const m = D.map[mapState.term].find((o) => o.n.toLowerCase() === text);
  if (m || !text) { mapState.mep = m || null; drawMap(); }
});
listNames();

/* ------------------------------------------------------------------------ */
/* 4. After Ukraine: the timeline, then one country at a time                */
/* ------------------------------------------------------------------------ */

function drawTimeline() {
  const H = 340, [chart, W] = canvas("timeline-chart", H);
  const narrow = W < 560, start = Date.UTC(2019, 6, 1), end = Date.UTC(2027, 0, 1);
  const x = (time) => 34 + ((time - start) / (end - start)) * (W - 46);
  const y = (number) => 290 - ((number - 60) / 40) * 240;
  const middle = (half) => Date.UTC(Number(half.slice(0, 4)), half.endsWith("1") ? 3 : 9, 1);   // middle of the half-year
  const invasion = Date.UTC(2022, 1, 24), election = Date.UTC(2024, 5, 9);

  chart.append(svg("rect", { x: x(invasion), y: 50, width: x(Date.UTC(2023, 1, 24)) - x(invasion), height: 240, fill: "#f8e7c4" }));
  for (const tick of [60, 70, 80, 90, 100]) {
    chart.append(svg("line", { x1: 34, x2: W - 12, y1: y(tick), y2: y(tick), stroke: LINE }),
      svg("text", { x: 27, y: y(tick) + 5, "text-anchor": "end", class: "soft" }, tick));
  }
  for (let year = 2020; year <= 2026; year++) {
    chart.append(svg("text", { x: x(Date.UTC(year, 6, 1)), y: 314, "text-anchor": "middle", class: "soft" }, narrow ? "’" + String(year).slice(2) : year));
  }
  for (const [date, label] of [[invasion, narrow ? "Invasion" : "Russia invades Ukraine"], [election, narrow ? "Election" : "European election"]]) {
    chart.append(svg("line", { x1: x(date), x2: x(date), y1: 30, y2: 290, stroke: NAVY, "stroke-width": 1.5 }),
      svg("text", { x: x(date) + 6, y: 40, class: "strong" }, label));
  }
  const enough = D.timeline.filter((h) => h.votes >= 5);
  const blank = (x(middle("2024H1")) + x(middle("2025H2"))) / 2;
  chart.append(svg("text", { x: blank, y: y(88), "text-anchor": "middle", class: "soft" }, narrow ? "" : "too few votes"));

  // Half-years that follow each other make one piece of line, so an empty period leaves a gap
  const pieces = [];
  enough.forEach((h, i) => {
    if (i && middle(h.half) - middle(enough[i - 1].half) < 200 * 864e5) pieces[pieces.length - 1].push(h);
    else pieces.push([h]);
  });
  for (const [key, colour, name, nameY] of [["group_ai", "#1b62b5", narrow ? "Same group" : "Same political group", 40], ["country_ai", "#b8431f", "Same country", y(66)]]) {
    const at = (h, suffix = "") => `${x(middle(h.half)).toFixed(1)},${y(same(h[key + suffix])).toFixed(1)}`;
    for (const piece of pieces) {
      chart.append(svg("polygon", { points: [...piece.map((h) => at(h, "_hi")), ...piece.slice().reverse().map((h) => at(h, "_lo"))].join(" "), fill: colour, opacity: 0.16 }),
        svg("polyline", { points: piece.map((h) => at(h)).join(" "), fill: "none", stroke: colour, "stroke-width": 3, "stroke-linejoin": "round" }));
    }
    for (const h of enough) {
      const dot = svg("circle", { cx: x(middle(h.half)), cy: y(same(h[key])), r: 6, fill: colour, stroke: "#fffdf8", "stroke-width": 2 });
      tip(dot, `${h.half.endsWith("1") ? "January to June" : "July to December"} ${h.half.slice(0, 4)}`,
        [`Same political group: ${people(h.group_ai)} of 100`, `Same country: ${people(h.country_ai)} of 100`, `${h.votes} votes`]);
      chart.append(dot);
    }
    chart.append(svg("text", { x: 36, y: nameY, class: "strong", fill: colour }, name));
  }

  const { year: oneYear, term } = D.invasion;
  fillTable("invasion-table", ["Of 100 MEPs, how many vote the same way?", "Year before", "Year after", "All before", "All after"],
    [["From the same country", ...[...oneYear.countries, ...term.countries].map(people)],
     ["From the same political group", ...[...oneYear.groups, ...term.groups].map(people)],
     ["Number of votes", ...oneYear.votes, ...term.votes]]);
}

/** One country: how often do its MEPs vote against their own group? Poland when the visitor has not chosen. */
function drawCountry() {
  const code = home || "POL", name = inText(code), all = D.breaks.countries;
  const periods = [["before", "Before the invasion", "2019 to February 2022"], ["after", "After the invasion", "to the 2024 election"], ["term10", "New Parliament", "since the 2024 election"]];
  $("country-title").textContent = `Did the MEPs of ${name} go their own way?`;
  $("country-intro").textContent = (home ? "" : "We start with Poland, where the tour ended. Pick your country at the top of the page to see yours. ") +
    "Out of 100 times an MEP voted, how often was it against the choice of their own political group?";

  const rows = periods.map(([period, title, dates]) => {
    const mine = all.find((r) => r.code === code && r.period === period);
    const others = all.filter((r) => r.code !== code && r.period === period);
    return { title, dates, mine, me: mine ? (100 * mine.breaks) / mine.judged : null, rest: (100 * sum(others.map((r) => r.breaks))) / sum(others.map((r) => r.judged)) };
  });
  const [chart, W] = canvas("country-chart", rows.length * 92);
  const most = Math.max(...rows.flatMap((r) => [r.me || 0, r.rest])), narrow = W < 560;
  const left = narrow ? 0 : 230, x = (v) => (v / most) * (W - left - (narrow ? 130 : 190));
  rows.forEach((row, i) => {
    const top = i * 92 + (narrow ? 24 : 6);
    chart.append(svg("text", { x: 0, y: narrow ? top - 8 : top + 20, class: "strong" }, narrow ? `${row.title}, ${row.dates}` : row.title));
    if (!narrow) chart.append(svg("text", { x: 0, y: top + 40, class: "soft" }, row.dates));
    for (const [value, y, colour, stroke, who] of [[row.me, top, GOLD, NAVY, countryName(code)], [row.rest, top + 29, "#cbc3ae", "none", "other countries"]]) {
      if (value === null) { chart.append(svg("text", { x: left, y: y + 18, class: "soft" }, `${who}: no MEPs then`)); continue; }
      chart.append(svg("rect", { x: left + 1, y: y + 1, width: Math.max(2, x(value)), height: 23, rx: 4, fill: colour, stroke, "stroke-width": 1.2 }));
      const text = svg("text", { x: left + x(value) + 10, y: y + 18 });
      text.append(svg("tspan", { class: "strong" }, value.toFixed(1)), svg("tspan", { class: "soft", dx: 7 }, who));
      chart.append(text);
    }
  });

  const [before, after] = rows;
  let words = "";
  if (before.mine && after.mine) {
    const step = after.me - before.me;
    words = Math.abs(step) < 1 ? `For ${name}, little changed after the invasion: ${before.me.toFixed(1)} times out of 100 before, ${after.me.toFixed(1)} after.`
      : `After the invasion, MEPs of ${name} voted against their group ${step > 0 ? "more" : "less"} often: ${before.me.toFixed(1)} times out of 100 before, ${after.me.toFixed(1)} after.`;
    const t = after.mine.types, together = (t.party_and_country || 0) + (t.country_only || 0);
    if (after.mine.breaks) words += ` In ${outOf100(together / after.mine.breaks)} of 100 of those cases, they sided with most of their country.`;
  }
  const few = rows.filter((r) => r.mine && r.mine.judged < 500);
  if (few.length) words += " Careful, this country has few MEPs, so a handful of votes can move these numbers.";
  $("country-reading").textContent = words.trim();
}

/* ------------------------------------------------------------------------ */
/* 5. Amendments: who wrote it?                                              */
/* ------------------------------------------------------------------------ */

const predictState = { term: 10, author: "EPP" };
const authorName = (code) => (code === "COMMITTEE" ? "a committee" : code === "GUE_NGL" ? "The Left" : `the ${groupName(code)}`);

function drawPredict() {
  const { term } = predictState;
  const available = D.amendments.pass.filter((r) => r.term === term);
  const order = [...GROUP_ORDER, "COMMITTEE"].filter((code) => available.some((r) => r.author === code));
  if (!order.includes(predictState.author)) predictState.author = order[0];
  const author = predictState.author;

  $("predict-authors").replaceChildren(...order.map((code) => {
    const button = html("button", "", { type: "button", "aria-pressed": String(code === author), "data-author": code }), name = html("b");
    if (code !== "COMMITTEE") name.append(swatch(GROUP_COLOUR[code]));
    name.append(code === "COMMITTEE" ? "A committee" : groupName(code));
    button.append(name,
      html("small", code === "COMMITTEE" ? "MEPs of all groups" : GROUP_PLAIN[code][1].split(", ")[0]));
    button.addEventListener("click", () => { predictState.author = code; drawPredict(); $("predict-authors").querySelector(`[data-author="${code}"]`).focus(); });
    return button;
  }));

  // What happened to this author's amendments
  const row = available.find((r) => r.author === author), share = row.adopted / row.n;
  const said = share > 0.8 ? "Almost all of them pass." : share > 0.6 ? "Most of them pass." : share > 0.4 ? "It can go either way." : share > 0.1 ? "Most of them fail." : "Almost all of them fail.";
  const meter = html("div", "", { class: "meter", "aria-hidden": "true" });
  meter.style.setProperty("--share", percent(share, 1));
  $("predict-verdict").replaceChildren(html("p", said, { class: "said" }),
    html("p", `${row.adopted.toLocaleString("en-GB")} of the ${row.n.toLocaleString("en-GB")} amendments written by ${authorName(author)} were adopted.`), meter);

  // Who supported them: one bar per group, from the left of the room to the right
  const backing = D.amendments.backing.filter((r) => r.term === term && r.author === author)
    .sort((a, b) => GROUP_ORDER.indexOf(a.group) - GROUP_ORDER.indexOf(b.group));
  const others = backing.filter((r) => r.group !== author).sort((a, b) => b.for / b.n - a.for / a.n);
  const best = others[0], worst = others[others.length - 1];
  const list = html("ul", "", { class: "bar-list" });
  for (const r of backing) {
    const item = html("li"), name = html("span", "", { class: "bar-name" });
    name.append(html("b", groupName(r.group)), html("small", r.group === author ? "the author" : GROUP_PLAIN[r.group][1].split(", ")[0]));
    const track = html("span", "", { class: "track" }), bar = html("i");
    bar.style.width = percent(r.for / r.n, 1);
    bar.style.background = GROUP_COLOUR[r.group];
    track.append(bar);
    item.append(name, track, html("span", percent(r.for / r.n), { class: "bar-n" }));
    list.append(item);
  }
  $("predict-chart").replaceChildren(html("h3", "Who supports them?"),
    html("p", `Best ally: ${groupName(best.group)}, which voted for ${percent(best.for / best.n)} of them. Least likely: ${groupName(worst.group)}, with ${percent(worst.for / worst.n)}.`), list,
    html("p", "A group supports an amendment when most of its MEPs who are there vote for it. Amendments written by several groups together are not counted here.", { class: "reading" }));
}
toggle("predict-term", [[10, "2024–now"], [9, "January to July 2024"]], 10, (term) => { predictState.term = term; drawPredict(); });
drawPredict();

// The strict scores (from notebook 50_forecast)
fillTable("predict-scores", ["What we guess", "Tested on", "Always the same answer", "Decision tree", "Logistic regression"],
  [["(a)", "all", "Does it pass? All topics"], ["(a)", "migration", "Does it pass? Migration only"],
   ["(b)", "all", "Does a group support it? All topics"], ["(b)", "migration", "Does a group support it? Migration only"]].map(([target, subset, label]) => {
    const rows = D.amendments.scores.filter((r) => r.target.startsWith(target) && r.subset.startsWith(subset));
    return [label, rows[0].n.toLocaleString("en-GB"), ...["baseline", "decision", "logistic"].map((m) => rows.find((r) => r.model.startsWith(m)).macro_f1.toFixed(2))];
  }));

/* ------------------------------------------------------------------------ */
/* 6. Every vote: search a text, then see who said yes                       */
/* ------------------------------------------------------------------------ */

// One entry per text. Its votes are ordered: the final vote first, then the others as they were held.
const texts = [];
for (const v of D.votes) {
  let text = texts.find((t) => t.title === v.title);
  if (!text) texts.push(text = { title: v.title, votes: [] });
  text.votes.push(v);
}
for (const text of texts) {
  text.votes.sort((a, b) => (b.kind === "final") - (a.kind === "final") || a.date.localeCompare(b.date) || a.id - b.id);
  text.lead = text.votes[0];
}
fill("n-texts", texts.length);
const margin = (v) => Math.abs(v.counts[0] - v.counts[1]);
const passed = (v) => (v.result === "ADOPTED" ? "Adopted" : v.result === "REJECTED" ? "Rejected" : v.counts[0] > v.counts[1] ? "More yes than no" : "More no than yes");
const shortDate = (iso) => new Date(iso + "T12:00:00").toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
const voteState = { query: "", sort: "new", text: null, vote: null };

/** A name for one vote inside its text, e.g. "Amendment 60, after recital C". */
function voteLabel(v, i) {
  if (v.kind === "final") return "Final vote on the whole text";
  const part = v.subject ? v.subject.charAt(0).toLowerCase() + v.subject.slice(1) : "";
  if (v.number && /\d/.test(v.number)) return `Amendment ${v.number}${part ? ", " + part : ""}`;
  if (part) return `${v.kind === "amendment" ? "Amendment" : "Part of the text"}, ${part}`;
  return v.kind === "amendment" ? `Amendment (vote ${i + 1})` : `Part of the text (vote ${i + 1})`;
}

function drawVoteList() {
  const words = voteState.query.toLowerCase().split(/\s+/).filter(Boolean);
  const matches = texts.filter((t) => words.every((w) => t.title.toLowerCase().includes(w)));
  if (voteState.sort === "close") matches.sort((a, b) => margin(a.lead) - margin(b.lead));
  const list = $("vote-list");
  if (!matches.length) {
    list.replaceChildren(html("li", "No title has these words. Try a shorter one, like asylum or border.", { class: "empty" }));
    return;
  }
  list.replaceChildren(...matches.map((t) => {
    const button = html("button", "", { type: "button", "aria-current": String(t === voteState.text) });
    const [yes, no] = t.lead.counts;
    button.append(html("span", t.title), html("span", `${shortDate(t.lead.date)}. ${passed(t.lead)}, ${yes} to ${no}.${t.votes.length > 1 ? ` ${t.votes.length} votes.` : ""}`, { class: "meta" }));
    button.addEventListener("click", () => {
      voteState.text = t;
      voteState.vote = t.lead;
      list.querySelectorAll("button").forEach((b) => b.setAttribute("aria-current", String(b === button)));
      drawVote();
      if (window.innerWidth <= 860) $("vote-detail").scrollIntoView({ block: "start" });     // on a phone the result is below the list
    });
    const item = html("li");
    item.append(button);
    return item;
  }));
}

/** One bar cut in four: yes, no, abstained, not there. */
function splitBar(counts) {
  const bar = html("span", "", { class: "split", role: "img", "aria-label": counts.map((n, k) => `${n} ${CHOICE_ORDERED[k].label}`).join(", ") });
  counts.forEach((n, k) => {
    if (!n) return;
    const piece = html("i");
    piece.style.flexGrow = n;
    piece.style.background = CHOICE_ORDERED[k].colour;
    bar.append(piece);
  });
  return bar;
}
const CHOICE_ORDERED = [CHOICE.F, CHOICE.A, CHOICE[0], CHOICE["-"]];       // the order of the counts in data.js

function drawVote() {
  const { text, vote: v } = voteState, box = $("vote-detail");
  const [yes, no, abstain, absent] = v.counts;
  const head = html("h3", text.title);
  const parts = [head];
  if (text.votes.length > 1) {
    const label = html("label", `MEPs voted ${text.votes.length} times on this text`, { class: "picker wide" }), select = html("select");
    select.append(...text.votes.map((o, i) => html("option", `${voteLabel(o, i)}: ${o.counts[0]} to ${o.counts[1]}`, { value: o.id })));
    select.value = v.id;
    select.addEventListener("change", () => {
      voteState.vote = text.votes.find((o) => String(o.id) === select.value);
      drawVote();
      box.querySelector("select").focus();
    });
    label.append(select);
    parts.push(label);
  }
  parts.push(html("p", `${passed(v)}, ${yes} to ${no}`, { class: "said" }), splitBar(v.counts),
    html("p", `${niceDate(v.date)}. ${yes} yes, ${no} no, ${abstain} abstained, ${absent} not there. ` +
      `In an average group, ${people(v.group_ai)} of 100 voted the same way. In an average country, ${people(v.country_ai)}.`));
  const legend = html("div", "", { class: "legend" });
  legend.append(...CHOICE_ORDERED.map((c) => legendItem(c.colour, c.label)));
  parts.push(legend);

  const line = (name, small, counts, mine) => {
    const item = html("li", "", mine ? { class: "mine" } : {}), label = html("span", "", { class: "bar-name" });
    label.append(html("b", name), html("small", small));
    item.append(label, splitBar(counts), html("span", `${counts[0]} to ${counts[1]}`, { class: "bar-n" }));
    return item;
  };
  const groups = html("ul", "", { class: "bar-list votes" });
  groups.append(...GROUP_ORDER.filter((g) => v.groups[g]).map((g) => line(groupName(g), GROUP_PLAIN[g][1].split(", ")[0], v.groups[g])));
  parts.push(html("h4", "By political group, from the left of the room to the right"), groups);

  const share = (code) => v.countries[code][0] / Math.max(1, sum(v.countries[code].slice(0, 3)));
  const countries = html("ul", "", { class: "country-grid" });
  for (const code of Object.keys(v.countries).sort((a, b) => (b === home) - (a === home) || share(b) - share(a))) {
    const item = html("li", "", code === home ? { class: "mine" } : {}), [y, n] = v.countries[code];
    const name = html("span", countryName(code), { class: "c-name" });
    name.append(html("small", `${y} to ${n}`));
    item.append(name, splitBar(v.countries[code]));
    countries.append(item);
  }
  parts.push(html("h4", home && v.countries[home] ? `By country, ${inText(home)} first, then from most yes to least` : "By country, from most yes to least"), countries);
  const source = html("p");
  source.append(html("a", "See this vote name by name on HowTheyVote.eu", { href: `https://howtheyvote.eu/votes/${v.id}`, target: "_blank", rel: "noopener" }));
  box.replaceChildren(...parts, source);
}
$("vote-search").addEventListener("input", (event) => { voteState.query = event.target.value; drawVoteList(); });
toggle("vote-sort", [["new", "Newest first"], ["close", "Closest results first"]], "new", (sort) => { voteState.sort = sort; drawVoteList(); });
// Start on the Asylum Pact vote of the tour
voteState.text = texts.find((t) => t.votes.some((v) => v.id === pact.vote.id));
voteState.vote = voteState.text.votes.find((v) => v.id === pact.vote.id);
drawVoteList();
drawVote();

/* ------------------------------------------------------------------------ */
/* 7. The visitor's country, the menu, the window size                       */
/* ------------------------------------------------------------------------ */

// Every country picker of the page holds the same list and always shows the same country
const member = Object.keys(seatsPerCountry).sort((a, b) => countryName(a).localeCompare(countryName(b)));
document.querySelectorAll(".home-select").forEach((select) => {
  select.append(...member.map((code) => html("option", countryName(code), { value: code })));
  select.addEventListener("change", () => setHome(select.value));
});

/** Change the visitor's country everywhere: pickers, map, seats, and every chart. */
function setHome(code) {
  home = code;
  document.querySelectorAll(".home-select").forEach((select) => { select.value = code; });
  document.querySelectorAll("#view-map [data-code]").forEach((node) => node.classList.toggle("home", node.dataset.code === code));
  const n = seatsPerCountry[star()], spread = new Set(now.seats.filter((s) => s.c === star() && s.g !== "NI").map((s) => s.g)).size;
  $("home-hello").textContent = code
    ? `${atStart(code)} sends ${n} people to the European Parliament. From now on, they are in gold.`
    : "We will point out your country's members all along the page.";
  fill("star-seats", `${n} MEPs of ${inText(star())}`);
  fill("star-spread", `Look at the ringed seats: the MEPs of ${inText(star())} ${spread === 1 ? "all sit in one group" : `are spread over ${spread === realGroups.size ? "all" : spread + " of the"} ${realGroups.size} groups`}.`);
  $("id-random").textContent = code ? `Meet another MEP of ${inText(code)}` : "Meet another MEP";
  if (code) showMep(now.seats.find((s) => s.c === code && s.g !== "NI") || now.seats.find((s) => s.c === code));
  writeResult();
  if (seating) showStep(current); else if (STEPS[current].view) showStep(current);
  drawCharts();
  drawVote();
}
function drawCharts() { drawUnity(); drawMap(); drawTimeline(); drawCountry(); }
setHome("");

// Draw again when the width of the window changes (the charts use real pixels)
let lastWidth = window.innerWidth, waiting;
window.addEventListener("resize", () => {
  if (window.innerWidth === lastWidth) return;
  lastWidth = window.innerWidth;
  clearTimeout(waiting);
  waiting = setTimeout(drawCharts, 150);
});

// The menu button of small screens
const menu = $("menu"), menuButton = $("menu-button");
const openMenu = (open) => { menu.classList.toggle("open", open); menuButton.setAttribute("aria-expanded", String(open)); };
menuButton.addEventListener("click", () => openMenu(!menu.classList.contains("open")));
menu.addEventListener("click", (event) => { if (event.target.closest("a")) openMenu(false); });
document.addEventListener("keydown", (event) => { if (event.key === "Escape" && menu.classList.contains("open")) { openMenu(false); menuButton.focus(); } });

// The menu shows where the reader is
const menuWatcher = new IntersectionObserver((entries) => {
  entries.forEach((entry) => {
    if (!entry.isIntersecting) return;
    menu.querySelectorAll("a").forEach((a) => {
      if (a.getAttribute("href") === "#" + entry.target.id) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    });
  });
}, { rootMargin: "-40% 0px -55% 0px" });
document.querySelectorAll("main section[id]").forEach((section) => menuWatcher.observe(section));
