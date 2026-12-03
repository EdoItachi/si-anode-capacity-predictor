// Runs the question box logic from dashboard/index.html on known questions.
const fs = require("fs"), path = require("path"), vm = require("vm");
const html = fs.readFileSync(path.join(__dirname, "..", "dashboard", "index.html"), "utf8");
const data = html.match(/const D = (\{.*?\});\r?\n/)[1];
const logic = fs.readFileSync(path.join(__dirname, "..", "dashboard_logic.js"), "utf8").replace(/\r\n/g, "\n");
if (!html.includes(logic.trim().slice(0, 200))) throw new Error("page logic differs from dashboard_logic.js");
const ctx = { module: { exports: {} } };
vm.createContext(ctx);
vm.runInContext("var D = " + data + ";\n" + logic, ctx);
const { answer, FALLBACK } = ctx.module.exports;
let fail = 0;
function check(q, parts) {
  const r = answer(q);
  const ok = parts.every(p => (p instanceof RegExp ? p.test(r.text) : r.text.includes(p)));
  if (!ok) fail++;
  console.log((ok ? "PASS " : "FAIL ") + q + "\n     " + r.text);
}
check("What is the capacity of Fig4b at cycle 50?", ["predicts"]);
check("capacity of fig4a at cycle 50", ["721 mAh/g", "736 mAh/g measured"]);
check("predict Fig4b cycle 100", ["965 mAh/g"]);
check("At which cycle does Fig4a fall to 80 percent?", [/^Fig4a falls to 80 percent of its first cycle capacity at cycle 6 \(measured in the file\)\.$/]);
check("When does fig4a reach 50%?", [/^Fig4a falls to 50 percent of its first cycle capacity at cycle 28 \(measured in the file\)\.$/]);
check("cycle life of Fig4b", ["80 percent of its first cycle capacity at cycle 11", "50 percent of its first cycle capacity at cycle 46", /^(?!.*Fig5)/]);
check("cycle life of the full cell", ["at cycle 27", "does not fall to 50 percent"]);
check("Fig5b 80 percent and 50 percent", ["cycle 22", "cycle 59", /^Fig5b/, /^(?!.*Fig4)/]);
check("Compare all cells at cycle 100", ["Fig4a 504", "Fig4b 965"]);
check("How much capacity does Fig5b lose between cycle 20 and 40?", ["measured in the file", "between cycle 20 and 40"]);
check("What is the equation for Fig4a?", ["Capacity = ", "e^("]);
check("What did the paper report?", ["21.9%", "29.3%", "58.1%", "35.4%"]);
check("retention of composite at cycle 100", ["Fig4a keeps 21.8 percent"]);
check("capacity of half cell at cycle 10", ["both half cells"]);
check("Fig4a at cycle 140", ["rough guess"]);
check("What is the weather today?", [FALLBACK]);
check("tell me about silicon", [FALLBACK]);
console.log(fail ? fail + " FAILED" : "All checks passed");
process.exit(fail ? 1 : 0);
