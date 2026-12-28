import attacks from "./attacks.js";
const $ = s => document.querySelector(s), fa = n => String(n).replace(/\d/g, d => "۰۱۲۳۴۵۶۷۸۹"[d]);
// name, wanted, in stock, really the same part?
const TRIES = [
  ["پسوند پنهان", "بلبرینگ SKF 6205-2RS", "بلبرینگ SKF 6205-2RS، C3", false],
  ["یک قطعه، دو املا", "BRG SKF 62052RS", "بلبرینگ ۶۲۰۵ دوطرف لاستیک اس کا اف", true],
  ["یک رقم اختلاف", "کنتاکتور SIEMENS 3RT2027-1BB40", "کنتاکتور SIEMENS 3RT2028-1BB40", false],
  ["ولتاژ دیگر", "کنتاکتور زیمنس 3RT2025 بوبین ۲۴ ولت", "کنتاکتور زیمنس 3RT2025 بوبین ۲۲۰ ولت", false],
  ["فقط پایه‌اش", "سنسور OMRON E2E-X5ME1", "پایه سنسور OMRON E2E-X5ME1", false],
  ["فارسی و لاتین", "کنتاکتور زیمنس ۳RT۲۰۲۷ ۱BB۴۰ خط ۲", "SIEMENS 3RT2027-1BB40 CONTACTOR", true]
];
const up = s => Rules.norm(s).toUpperCase();
const likeness = (a, b) => Similarity.ratio(up(a), up(b));
const truth = () => $("input[name=truth]:checked").value === "same";
const setTruth = v => { $(`input[name=truth][value=${v ? "same" : "diff"}]`).checked = true; };
const score = { tries: 0, old: 0, mine: 0 };
let lines = null, runId = 0;

function kindOf(c) {
  const k = [...c.a.kinds, ...c.b.kinds], b = c.a.brand || c.b.brand;
  if (k.includes("bearing") || ["SKF", "FAG", "NSK", "INA", "NTN", "Koyo", "Timken"].includes(b)) return "bearing";
  return k.some(x => /sensor|seal|filter|cylinder|belt|chain/.test(x)) || ["Omron", "Burgmann", "Hydac", "Optibelt", "Renold", "Festo"].includes(b) ? "round" : "box";
}
// What each decision leads to, in words. The scene acts out the same thing.
function outcome(d, same) {
  if (d === "same") return same ? ["ok", "قطعه رسید، خط راه افتاد"] : ["bad", "قطعهٔ اشتباه نصب شد، خط خوابید"];
  if (d === "engineer") return ["wait", "نگهش داشت تا مهندس ببیند"];
  return same ? ["bad", "قطعه را نشناخت، دوباره می‌خرند"] : ["ok", "قطعهٔ اشتباه را برگرداند"];
}
function say(id, cls, head, why) { const e = $(id); e.dataset.state = cls; e.querySelector("strong").textContent = head; e.querySelector("p").textContent = why; }

function send() {
  const a = $("#a").value.trim(), b = $("#b").value.trim(), same = truth(), id = ++runId;
  if (!a || !b) { (a ? $("#b") : $("#a")).focus(); return; }
  const r = likeness(a, b), c = Rules.compare(a, b), old = r >= Similarity.LIMIT ? "same" : "different";
  const whyOld = `متن‌ها ${fa(Math.floor(r * 100))}٪ شبیه‌اند؛ مرز قبول ۸۵٪ است`;
  const A = outcome(old, same), B = outcome(c.verdict, same);
  const end = () => { if (id !== runId) return; say("#s1", A[0], A[1], whyOld); };
  const end2 = () => {
    if (id !== runId) return; say("#s2", B[0], B[1], c.why);
    const fooled = c.verdict === "same" && !same; $("#win").hidden = !fooled;
    score.tries++; score.old += old === "same" && !same; score.mine += fooled;
    $("#score").textContent = `در ${fa(score.tries)} آزمایش شما، شباهت متن ${fa(score.old)} بار قطعهٔ اشتباه نصب کرد و قطعه‌یاب ${fa(score.mine)} بار.`;
  };
  $("#win").hidden = true;
  if (!lines) { end(); end2(); return; }
  say("#s1", "", "دارد تصمیم می‌گیرد", ""); say("#s2", "", "دارد تصمیم می‌گیرد", "");
  const kind = kindOf(c); lines.forEach(l => l.setup(kind, a, b));
  lines[0].run(old, same, end); lines[1].run(c.verdict, same, end2);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) for (let i = 0; i < 420; i++) lines.forEach(l => l.step(1 / 60));
}
// On a phone the lines sit below the form, so bring them into view.
function show() { if (innerWidth <= 720) $("#stage").scrollIntoView({ behavior: "smooth" }); }
function load(a, b, same) { $("#a").value = a; $("#b").value = b; setTruth(same); send(); }

TRIES.forEach(t => { const e = Object.assign(document.createElement("button"), { type: "button", textContent: t[0] }); e.onclick = () => { load(t[1], t[2], t[3]); show(); }; $("#tries").append(e); });
$("#form").onsubmit = e => { e.preventDefault(); send(); if ($("#a").value.trim() && $("#b").value.trim()) { document.activeElement.blur(); show(); } };
attacks.forEach(([a, b]) => {
  const li = document.createElement("li"), bt = Object.assign(document.createElement("button"), { type: "button" });
  const bad = likeness(a, b) >= Similarity.LIMIT; li.className = bad ? "hit" : "";
  bt.append(Object.assign(document.createElement("bdi"), { textContent: a }), Object.assign(document.createElement("bdi"), { textContent: b }));
  bt.onclick = () => { load(a, b, false); if (innerWidth <= 720) show(); else scrollTo({ top: 0, behavior: "smooth" }); }; li.append(bt); $("#attacks").append(li);
});
$("#n-all").textContent = fa(attacks.length); $("#n-old").textContent = fa(document.querySelectorAll(".hit").length);
const slips = attacks.filter(([a, b]) => Rules.compare(a, b).verdict === "same").length;
$("#n-mine").textContent = slips ? fa(slips) + " تا" : "هیچ‌کدام را";
$("#more").onclick = e => { $("#attacks").classList.add("all"); e.target.remove(); };

async function start() {
  await Promise.all([document.fonts.load("700 40px Beiruti", "بلبرینگ"), document.fonts.load("700 40px Beiruti", "SKF 6205")]).catch(() => {});
  try {
    const { Line, makeRenderer } = await import("./line.js");
    const canvas = $("#stage canvas"), R = makeRenderer(canvas), boxes = [$("#l1"), $("#l2")];
    lines = [new Line(), new Line()]; window.__lines = lines;
    let last = performance.now(), seen = true, W = 0, H = 0;
    new IntersectionObserver(e => { seen = e[0].isIntersecting; }).observe($("#stage"));
    const draw = () => {
      const s = $("#stage").getBoundingClientRect();
      if (s.width !== W || s.height !== H) { W = s.width; H = s.height; R.setPixelRatio(Math.min(devicePixelRatio, 2)); R.setSize(W, H, false); }
      boxes.forEach((el, i) => { const r = el.getBoundingClientRect(), y = s.bottom - r.bottom; R.setViewport(0, y, r.width, r.height); R.setScissor(0, y, r.width, r.height); lines[i].frame(r.width / r.height); R.render(lines[i].scene, lines[i].camera); });
    };
    const loop = now => { const dt = Math.min(.05, (now - last) / 1000); last = now; if (seen) { lines.forEach(l => l.step(dt)); draw(); } requestAnimationFrame(loop); };
    window.__draw = draw; requestAnimationFrame(loop);
  } catch (e) { console.warn("3D off:", e.message); lines = null; document.body.classList.add("flat"); }
  load(...TRIES[0].slice(1));
}
start();
