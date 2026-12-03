/* Question box and fitted curve logic. Uses only the numbers in D. */
var FALLBACK = "I can answer questions about capacity, cycle life, the equation and the paper values for the four cells. Try one of the examples.";

function predict(c, x) {
  return c.better === "exponential" ? c.a * Math.exp(-c.b * x) + c.c : c.m * x + c.k;
}
function measured(c, x) {
  var v = c.meas[String(x)];
  return v === undefined ? null : v;
}
function r0(v) { return Math.round(v).toLocaleString("en-US"); }
function equationText(c) {
  if (c.better === "exponential") {
    return "Capacity = " + c.a.toFixed(1) + " × e^(−" + c.b.toFixed(4) + " × cycle) + " + c.c.toFixed(1);
  }
  return "Capacity = " + c.m.toFixed(2) + " × cycle + " + c.k.toFixed(1);
}

function findCells(t) {
  var out = [];
  var re = /(?:\bfig(?:ure)?\s*|\b)([45])\s*([ab])\b/g, m;
  while ((m = re.exec(t)) !== null) {
    var k = "Fig" + m[1] + m[2];
    if (D.cells[k] && out.indexOf(k) < 0) out.push(k);
  }
  if (out.length) return { cells: out };
  if (/composite/.test(t)) return { cells: ["Fig4a"] };
  if (/limited|capped/.test(t)) return { cells: ["Fig5b"] };
  if (/full\s*cell/.test(t)) return { cells: ["Fig5a"] };
  if (/half\s*cell/.test(t)) {
    if (/(se|electrolyte)\s*-?\s*free/.test(t)) return { cells: ["Fig4b"] };
    return { cells: [], ambiguous: "Fig4a and Fig4b are both half cells. Please name one, for example Fig4b." };
  }
  return { cells: [] };
}

function findNumbers(t) {
  var s = t.replace(/(?:\bfig(?:ure)?\s*|\b)[45]\s*[ab]\b/g, " ");
  var pct = [];
  s = s.replace(/(\d+(?:\.\d+)?)\s*(?:%|percent|per cent)/g, function (_, n) { pct.push(parseFloat(n)); return " "; });
  var cyc = (s.match(/\d+/g) || []).map(Number).filter(function (n) { return n >= 1; });
  return { pct: pct, cycles: cyc };
}

function has(t, words) {
  return words.some(function (w) { return new RegExp("\\b" + w).test(t); });
}

function capSentence(k, x) {
  var c = D.cells[k], p = predict(c, x), m = measured(c, x);
  var s = k + " at cycle " + x + ": the fitted curve predicts " + r0(p) + " mAh/g.";
  if (m !== null) s += " The file has " + r0(m) + " mAh/g measured.";
  else s += " This cycle is not in the file" + (x > c.lastCycle ? ", so treat the prediction as a rough guess." : ".");
  return s;
}

function lifeSentence(k, pct) {
  var c = D.cells[k], v = pct === 80 ? c.life80 : c.life50;
  if (v === null) return k + " does not fall to " + pct + " percent in the measured " + c.lastCycle + " cycles (measured in the file).";
  return k + " falls to " + pct + " percent of its first cycle capacity at cycle " + v + " (measured in the file).";
}

/* Returns {text, cell, cycles, all} or the fallback. Never guesses. */
function answer(q) {
  var t = (q || "").toLowerCase();
  var found = findCells(t), cells = found.cells, n = findNumbers(t);
  var cyc = n.cycles.filter(function (x) { return x <= 1000; });
  var none = { text: FALLBACK, cell: null, cycles: [], all: false, understood: false };
  var needCell = function () {
    return { text: found.ambiguous || "Please name a cell: Fig4a, Fig4b, Fig5a or Fig5b.", cell: null, cycles: [], all: false, understood: false };
  };

  if (has(t, ["paper", "report", "claim", "publish"])) {
    var list = cells.length ? cells : D.order;
    var parts = list.map(function (k) {
      return k + " " + D.cells[k].paper.toFixed(1) + "% (ours " + D.cells[k].ret100.toFixed(1) + "%)";
    });
    return { text: "The paper's claims for capacity kept after 100 cycles: " + parts.join(", ") +
      ". Our numbers are measured in the files.", cell: cells[0] || null, cycles: [100], all: !cells.length, understood: true };
  }

  if (has(t, ["equation", "formula"])) {
    if (!cells.length) return needCell();
    var c = D.cells[cells[0]];
    return { text: "The best fit for " + cells[0] + " is " + equationText(c) +
      ", found from cycles " + c.train[0] + " to " + c.train[1] + ".", cell: cells[0], cycles: [], all: false, understood: true };
  }

  var lifeQ = n.pct.some(function (p) { return p === 80 || p === 50; }) || has(t, ["cycle life", "life"]);
  if (lifeQ) {
    var pcts = n.pct.filter(function (p) { return p === 80 || p === 50; });
    if (!pcts.length) pcts = [80, 50];
    if (n.pct.some(function (p) { return p !== 80 && p !== 50; }) && !n.pct.some(function (p) { return p === 80 || p === 50; })) {
      return { text: "I only have cycle life at 80 and 50 percent of the first cycle.", cell: null, cycles: [], all: false, understood: false };
    }
    var lc = cells.length ? cells : D.order;
    var lines = [];
    lc.forEach(function (k) { pcts.forEach(function (p) { lines.push(lifeSentence(k, p)); }); });
    var hc = [];
    lc.forEach(function (k) { pcts.forEach(function (p) { var v = p === 80 ? D.cells[k].life80 : D.cells[k].life50; if (v) hc.push(v); }); });
    return { text: lines.join(" "), cell: lc.length === 1 ? lc[0] : null, cycles: lc.length === 1 ? hc : [], all: lc.length > 1, understood: true };
  }

  if (has(t, ["lose", "lost", "loss", "drop", "fall", "between", "change"]) && cyc.length >= 2) {
    if (!cells.length) return needCell();
    var k = cells[0], c2 = D.cells[k], x1 = Math.min(cyc[0], cyc[1]), x2 = Math.max(cyc[0], cyc[1]);
    var m1 = measured(c2, x1), m2 = measured(c2, x2), src, v1, v2;
    if (m1 !== null && m2 !== null) { v1 = m1; v2 = m2; src = "measured in the file"; }
    else { v1 = predict(c2, x1); v2 = predict(c2, x2); src = "predicted by the fitted curve"; }
    return { text: k + " goes from " + r0(v1) + " to " + r0(v2) + " mAh/g between cycle " + x1 + " and " + x2 +
      ", a loss of " + r0(v1 - v2) + " mAh/g (" + src + ").", cell: k, cycles: [x1, x2], all: false, understood: true };
  }

  if (has(t, ["compare", "all"]) && cyc.length) {
    var x = cyc[0];
    var ps = D.order.map(function (k) {
      var m = measured(D.cells[k], x);
      return k + " " + r0(predict(D.cells[k], x)) + (m !== null ? " (measured " + r0(m) + ")" : " (not in file)");
    });
    return { text: "At cycle " + x + " the fitted curves predict, in mAh/g: " + ps.join(", ") + ".",
      cell: null, cycles: [x], all: true, understood: true };
  }

  if (has(t, ["retention", "retain", "kept", "keep"])) {
    if (!cells.length) return needCell();
    var k3 = cells[0], c3 = D.cells[k3], x3 = cyc.length ? cyc[0] : 100, m3 = measured(c3, x3);
    if (m3 !== null) {
      return { text: k3 + " keeps " + (100 * m3 / c3.first).toFixed(1) + " percent of its first cycle capacity at cycle " + x3 +
        " (measured in the file).", cell: k3, cycles: [x3], all: false, understood: true };
    }
    return { text: k3 + " keeps about " + (100 * predict(c3, x3) / c3.first).toFixed(1) + " percent at cycle " + x3 +
      " (predicted by the fitted curve, beyond the measured cycles, so a rough guess).", cell: k3, cycles: [x3], all: false, understood: true };
  }

  if ((has(t, ["capacity", "predict", "value", "cycle", "what"])) && cyc.length) {
    if (!cells.length) return needCell();
    return { text: capSentence(cells[0], cyc[0]), cell: cells[0], cycles: [cyc[0]], all: false, understood: true };
  }

  if (cells.length && !cyc.length && has(t, ["capacity", "predict"])) {
    return { text: "Please give a cycle number, for example: capacity of " + cells[0] + " at cycle 50.", cell: cells[0], cycles: [], all: false, understood: false };
  }
  return none;
}

if (typeof module !== "undefined") module.exports = { answer: answer, predict: predict, FALLBACK: FALLBACK };
