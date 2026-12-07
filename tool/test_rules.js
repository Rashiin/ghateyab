// Run with: node tool/test_rules.js
const R = require("./rules.js");
const same = (a, b) => { const x = R.read(a), y = R.read(b); return x.identified && y.identified && x.key === y.key; };
const cases = [
  ["SKF 6205-2RS", "بلبرینگ ۶۲۰۵ دوطرف لاستیک اس کا اف", true],
  ["SKF 6205-2RS", "SKF 6205-2RS C3", false],
  ["SKF 6205-2RS", "SKF 6205-2Z", false],
  ["SKF 6205-2RS", "FAG 6205-2RS", false],
  ["BRG SKF 62052RS", "6205 2RS SKF", true],
  ["FESTO ADN 32 25 A P A", "FESTO ADN 32 50 A P A", false],
  ["زیمنس 3RT2025-1BB40 24VDC", "SIEMENS 3RT2025-1BB40", true],
  ["SIEMENS 3RT2027 1BB40", "کنتاکتور زیمنس 3RT2027-1BB40", true],
  ["امرن E2E-X5ME1 M18", "OMRON E2E-X5ME1", true],
  ["امرن E2E-X5ME1", "OMRON E2E-X5ME2", false],
  ["تسمه SPB 1250 اپتی بلت", "OPTIBELT SPB1250", true],
  ["تسمه SPB 1250 اپتی بلت", "OPTIBELT SPB 1400", false],
  ["رولبرینگ اس‌کی‌اف ۶۲۰۷ دوطرف فلزی", "SKF 6207-2Z", true],
];
let fail = 0;
for (const [a, b, want] of cases) { const got = same(a, b); if (got !== want) { fail++; console.log("FAIL", a, "|", b, "want", want, R.read(a), R.read(b)); } }
const unread = ["بلبرینگ ۶۲۰۵ دوطرف لاستیک", "SKF FAG 6205", "کنتاکتور زیمنس ۲۵ آمپر بوبین ۲۴ ولت"];
for (const d of unread) if (R.read(d).identified) { fail++; console.log("FAIL should go to engineer:", d, R.read(d)); }
console.log(fail ? fail + " failed" : "all " + (cases.length + unread.length) + " passed");
process.exit(fail ? 1 : 0);
