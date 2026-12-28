// Pairs of different parts written to look alike. Run with: node tests/test_attacks.js
const R = require("../tool/rules.js");
const pairs = require("./attacks.json");
const fooled = pairs.filter(([a, b]) => R.compare(a, b).verdict === "same" ||
  R.analyse([{ plant: "1", code: "a", desc: a }, { plant: "2", code: "b", desc: b }]).groups.length);
fooled.forEach(p => console.log("FOOLED", p.join(" | ")));
console.log(`browser rules: ${fooled.length} wrong merges on ${pairs.length} attacks`);
process.exit(fooled.length ? 1 : 0);
