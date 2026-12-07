// Score the rules against the English sample, where the true part of every row is known.
// Run with: python3 tool/make_sample_en.py && node tool/eval_en.js
const fs = require("fs");
const R = require("./rules.js");
const truth = require("./en/sample_truth.json");
const lines = fs.readFileSync(__dirname + "/en/sample.csv", "utf8").replace(/^﻿/, "").trim().split(/\r?\n/).slice(1);
function parse(l) {
  const out = [];
  let c = "", q = false;
  for (const ch of l) {
    if (ch === '"') q = !q;
    else if (ch === "," && !q) { out.push(c); c = ""; }
    else c += ch;
  }
  out.push(c);
  return out;
}
const rows = lines.map(parse).map(([plant, code, desc, qty, price]) => ({ plant, code, desc, qty, price }));
const rep = R.analyse(rows);
const part = i => truth[rows[i].code].part;
let found = 0, wrong = 0;
for (const g of rep.groups) {
  for (let a = 0; a < g.idx.length; a++) for (let b = a + 1; b < g.idx.length; b++) {
    if (part(g.idx[a]) && part(g.idx[a]) === part(g.idx[b])) found++;
    else { wrong++; console.log("WRONG", rows[g.idx[a]].desc, "|", rows[g.idx[b]].desc); }
  }
}
const by = {};
rows.forEach((r, i) => { if (part(i)) (by[part(i)] = by[part(i)] || []).push(i); });
const all = Object.values(by).reduce((s, v) => s + v.length * (v.length - 1) / 2, 0);
console.log("rows", rows.length, "groups", rep.groups.length, "pairs found", found, "of", all, "wrong", wrong, "review", rep.review.length);
rep.review.filter(i => part(i)).forEach(i => console.log("MISS", rows[i].desc, "|", rep.reads[i].whyEn));
process.exit(wrong ? 1 : 0);
