// Rules for reading a spare-part description without a language model.
//
// An item is identified only when one known manufacturer and exactly one complete part number are
// written in its description. Two items are grouped only when both are identified and both agree.
// Agreeing means the same number and the same remaining words: anything the rules do not recognise,
// such as a clearance, a voltage or «دست دوم», blocks the merge until an engineer looks. A missed
// group costs a saving; a wrong group can put the wrong part on a machine, so the rules prefer to miss.
(function (root) {
  "use strict";
  const WORDS = typeof module === "object" && module.exports ? require("./vocab.js") : VOCAB;

  // Manufacturer -> spellings seen in storekeepers' descriptions. Latin forms are matched as whole
  // words, Persian forms as phrases.
  const BRANDS = {
    "SKF": ["SKF", "اس کا اف", "اسکاف", "اس کی اف"],
    "FAG": ["FAG", "فاگ"],
    "INA": ["INA"],
    "NSK": ["NSK", "ان اس کا"],
    "NTN": ["NTN", "ان تی ان"],
    "Koyo": ["KOYO", "کویو"],
    "Timken": ["TIMKEN", "تیمکن"],
    "Siemens": ["SIEMENS", "زیمنس"],
    "Schneider": ["SCHNEIDER", "اشنایدر", "شنایدر"],
    "Telemecanique": ["TELEMECANIQUE", "تله مکانیک"],
    "ABB": ["ABB", "آ ب ب"],
    "Eaton": ["EATON", "MOELLER", "ایتون", "مولر"],
    "LS": ["LS ELECTRIC", "LSIS", "ال اس"],
    "Mitsubishi": ["MITSUBISHI", "میتسوبیشی"],
    "Omron": ["OMRON", "امرن", "اومرون", "امرون"],
    "Delta": ["DELTA ELECTRONICS"],
    "Danfoss": ["DANFOSS", "دانفوس"],
    "Yaskawa": ["YASKAWA", "یاسکاوا"],
    "Lenze": ["LENZE"],
    "SEW": ["SEW", "SEW-EURODRIVE", "اس ای دبلیو"],
    "Festo": ["FESTO", "فستو"],
    "SMC": ["SMC", "اس ام سی"],
    "Parker": ["PARKER", "پارکر"],
    "Rexroth": ["REXROTH", "BOSCH REXROTH", "رکسروت", "رکس روت"],
    "Camozzi": ["CAMOZZI", "کاموزی"],
    "Sick": ["SICK", "سیک"],
    "Pepperl+Fuchs": ["PEPPERL+FUCHS", "PEPPERL FUCHS", "P+F", "پپرل"],
    "IFM": ["IFM", "آی اف ام"],
    "Balluff": ["BALLUFF", "بالوف"],
    "Autonics": ["AUTONICS", "آتونیکس", "اتونیکس"],
    "Pilz": ["PILZ", "پیلز"],
    "Phoenix Contact": ["PHOENIX CONTACT", "PHOENIX", "فونیکس"],
    "Weidmuller": ["WEIDMULLER", "WEIDMÜLLER", "وایدمولر"],
    "Endress+Hauser": ["ENDRESS+HAUSER", "ENDRESS HAUSER", "E+H", "اندرس"],
    "Wika": ["WIKA", "ویکا"],
    "Grundfos": ["GRUNDFOS", "گراندفوس", "گروندفوس"],
    "Burgmann": ["BURGMANN", "EAGLEBURGMANN", "بورگمن"],
    "Hydac": ["HYDAC", "هایداک"],
    "Optibelt": ["OPTIBELT", "اپتی بلت", "اپتیبلت"],
    "Gates": ["GATES", "گیتس"],
    "Continental": ["CONTINENTAL", "کنتیننتال"],
    "Renold": ["RENOLD", "رنولد"],
    "Tsubaki": ["TSUBAKI", "تسوباکی"],
    "WEG": ["WEG"],
    "Legrand": ["LEGRAND", "لگراند"],
  };

  // Persian phrases storekeepers write in place of a bearing suffix.
  const SUFFIX_PHRASES = [
    [/دو ?طرف لاستیک(ی)?|لاستیکی دو ?طرف/g, " 2RS "],
    [/دو ?طرف فلزی|دو ?طرف کاور فلزی|فلزی دو ?طرف/g, " 2Z "],
    [/لقی ?C ?3/g, " C3 "],
  ];
  // Written after a number, these change which part it denotes, so they become part of the key.
  const MODIFIERS = new Set(["C2", "C3", "C4", "P5", "P6", "2RS", "2RSR", "2RS1", "2Z", "2ZR", "ZZ", "DDU", "HT", "RS", "Z"]);
  // Specs and units that carry digits but are never a part number on their own.
  const UNIT = /^\d+([.,]\d+)?(V|VDC|VAC|DC|AC|A|MA|W|KW|HP|KVA|MM|CM|M|BAR|PSI|RPM|HZ|NM|KG|L|LIT|MIC|MICRON|IP\d\d)$/;
  const THREAD = /^M\d{1,2}(X\d+([.,]\d+)?)?$/;
  const IP = /^IP\d{2}$/;
  const PLAIN_WORDS = new Set(["PLC", "HMI", "BRG", "NC", "NO", "DC", "AC", "VFD", "CPU", "IO", "LED", "PCS", "SET", "NEW", "OLD", "TYPE", "MODEL", "CODE", "PN", "QTY"]);
  // Short everyday words in English, Spanish, German, French and Italian descriptions. Words of five
  // letters or more already end a part number; these shorter ones would otherwise be read into it.
  // One- and two-letter words are left alone, because codes such as «ADN 32 25 A P A» use them.
  const STOP = new Set(("FOR AND THE WITH USED PUMP LINE BELT FAN OIL SEAL UNIT ROLL KIT PACK BOX SPARE PART ITEM " +
    "MECH SIDE LEFT TOP GEAR MAIN ROOM AREA HALL TANK ARM FROM INTO ONLY " +
    "BALL RING BOLT NUT HOSE PIPE PLUG BUSH COIL FUSE LAMP BULB CARD LOCK BASE HEAD BODY WIRE CORD CAP " +
    "PARA CON SIN DEL LAS LOS UNA UNO POR EJE " +
    "MIT UND DER DIE DAS VOM ZUM ZUR EIN " +
    "POUR AVEC LES DES UNE SUR PER").split(" "));

  const FA = "۰۱۲۳۴۵۶۷۸۹", AR = "٠١٢٣٤٥٦٧٨٩";
  function norm(s) {
    s = String(s == null ? "" : s);
    let out = "";
    for (const ch of s) {
      const f = FA.indexOf(ch), a = AR.indexOf(ch);
      if (f >= 0) out += String(f);
      else if (a >= 0) out += String(a);
      else if (ch === "ي" || ch === "ى") out += "ی";
      else if (ch === "ك") out += "ک";
      else if (ch === "ـ" || ch === "‎" || ch === "‏") continue;
      else if (ch === "‌") out += " ";
      else out += ch;
    }
    return out.replace(/[ً-ْ]/g, "").replace(/\s+/g, " ").trim();
  }

  function expand(text) {
    let t = norm(text).toUpperCase();
    for (const [re, rep] of SUFFIX_PHRASES) t = t.replace(re, rep);
    return t;
  }

  const LATIN_ALIAS = {};
  const PERSIAN_ALIAS = [];
  for (const [brand, aliases] of Object.entries(BRANDS)) {
    for (const a of aliases) {
      const n = norm(a).toUpperCase();
      if (/[A-Z]/.test(n)) LATIN_ALIAS[n] = brand;
      else PERSIAN_ALIAS.push([n, brand]);
    }
  }
  const LATIN_KEYS = Object.keys(LATIN_ALIAS).sort((a, b) => b.length - a.length);

  function escapeRe(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"); }
  const LATIN_RE = LATIN_KEYS.map(k => [new RegExp("(^|[^A-Z0-9])" + escapeRe(k) + "(?=$|[^A-Z0-9])"), LATIN_ALIAS[k]]);

  // Every manufacturer named in the text. More than one means the item is ambiguous.
  function brandsIn(text) {
    const t = norm(text).toUpperCase();
    const found = new Set();
    for (const [re, brand] of LATIN_RE) if (re.test(t)) found.add(brand);
    const padded = " " + t.replace(/[^؀-ۿA-Z0-9]+/g, " ") + " ";
    for (const [alias, brand] of PERSIAN_ALIAS) if (padded.includes(" " + alias + " ")) found.add(brand);
    return [...found];
  }

  // Latin and digit words, keeping the separators that sit inside a part number.
  function words(t) {
    const out = [];
    const re = /[A-Z0-9\u00C0-\u00D6\u00D8-\u00DE]+(?:[-/.+][A-Z0-9\u00C0-\u00D6\u00D8-\u00DE]+)*/g;
    let m;
    while ((m = re.exec(t))) out.push({ w: m[0], s: m.index, e: m.index + m[0].length });
    return out;
  }
  const key = w => w.replace(/[-/.+\s]/g, "");
  const hasDigit = w => /\d/.test(w);
  const isSpec = w => UNIT.test(w) || THREAD.test(w) || IP.test(w);
  // A Latin word that is plain language, not a code: it ends a part number.
  const isWord = w => PLAIN_WORDS.has(w) || STOP.has(w) || /[\u00C0-\u00DE]/.test(w) || (/^[A-Z]{5,}$/.test(w) && !MODIFIERS.has(w));

  // The part numbers written in a description, each as the text it came from and its key.
  //
  // Storekeepers write one number in pieces: «3RT2027 1BB40», «0110 D 020 BN4HC», «6205 دوطرف
  // لاستیک لقی C3». So Latin words that follow each other with only spaces or hyphens between them
  // are read as one number. Persian text, a manufacturer's name or a plain word ends it. A piece that
  // is left off in one description gives a different key, so the cost of this reading is a missed
  // group, never a wrong one.
  function partNumbers(text, brandAliases) {
    const t = expand(text);
    const ws = words(t);
    const runs = [];
    let cur = [];
    const flush = () => { if (cur.length) runs.push(cur); cur = []; };
    for (let i = 0; i < ws.length; i++) {
      const x = ws[i];
      if (brandAliases.has(x.w) || isWord(x.w)) { flush(); continue; }
      if (cur.length && !/^[\s\-]+$/.test(t.slice(cur[cur.length - 1].e, x.s))) flush();
      cur.push(x);
    }
    flush();
    const out = [];
    for (let run of runs) {
      // Specs at either end, such as 24VDC or M18, are not part of the number.
      while (run.length && isSpec(run[0].w)) run = run.slice(1);
      while (run.length && isSpec(run[run.length - 1].w)) run = run.slice(0, -1);
      if (!run.some(x => hasDigit(x.w))) continue;
      const txt = run.map(x => x.w).join(" ");
      const k = key(txt);
      if (k.length < 4) continue;
      if (/^\d+$/.test(k) && k.length > 7) continue; // a long bare number reads as a code or a quantity
      out.push({ text: txt, key: k, cuts: cuts(txt), s: run[0].s, e: run[run.length - 1].e });
    }
    const seen = new Set();
    return out.filter(p => !seen.has(p.key) && seen.add(p.key));
  }

  // Where a number is split between two digits: 1.250 and 12.50 have the same characters but are
  // different numbers. Empty when the storekeeper wrote no separator at all.
  function cuts(txt) {
    const out = [];
    let n = 0;
    for (let i = 0; i < txt.length; i++) {
      if (/[-/.+\s]/.test(txt[i])) { if (/\d/.test(txt[i - 1] || "") && /\d/.test(txt[i + 1] || "")) out.push(n); }
      else n++;
    }
    return out.join(",");
  }

  const UNIT_WORDS = { "ولت": "V", "آمپر": "A", "کیلووات": "KW", "وات": "W", "بار": "BAR", "میلیمتر": "MM" };
  const flat = s => norm(s).toUpperCase().replace(/[^A-Z0-9\u00C0-\u00DE\u0621-\u06D3]+/g, " ").trim();
  const byLength = (a, b) => b[0].length - a[0].length;
  const KINDS = Object.entries(WORDS.kinds).flatMap(([k, ws]) => ws.map(w => [flat(w), k])).sort(byLength);
  const PLACES = WORDS.places.map(w => [flat(w)]).sort(byLength);

  // What a description says besides the manufacturer and the number.
  function leftovers(desc, brand, pn) {
    const t = expand(desc);
    const tidy = s => " " + (s.match(/[A-Z0-9\u00C0-\u00DE\u0621-\u06D3]+(?:[.,/]\d+)*/g) || []).join(" ") + " ";
    let front = tidy(t.slice(0, pn.s)), back = tidy(t.slice(pn.e));
    const drop = w => {
      const has = x => x.includes(" " + w + " ");
      const had = has(front) || has(back);
      while (has(front)) front = front.replace(" " + w + " ", " ");
      while (has(back)) back = back.replace(" " + w + " ", " ");
      return had;
    };
    BRANDS[brand].map(flat).sort((x, y) => y.length - x.length).forEach(drop);
    // Places and «for» are read only after the number: before it they say what the item is. A place
    // may carry its own number, as in «خط ۲».
    back = back.replace(/ (FOR|PARA|برای)(?= )/g, "");
    for (const [w] of PLACES) back = back.replace(new RegExp(" " + escapeRe(w) + "( \\d{1,2})?(?= )", "g"), "");
    const kinds = new Set();
    for (const [w, k] of KINDS) if (drop(w)) kinds.add(k);
    if (kinds.size > 1) kinds.delete("sensor");
    const rest = (front + back).replace(/(\d) (ولت|آمپر|کیلووات|وات|بار|میلیمتر)(?= )/g, (_, d, u) => d + UNIT_WORDS[u]);
    return { kinds: [...kinds], extras: [...new Set(rest.split(/\s+/).filter(Boolean))].sort() };
  }

  // Can these readings, which share a manufacturer and number, be one part? Returns the reason if not.
  function clash(rs) {
    const ex = new Set(rs.map(r => r.extras.join(" ")));
    if (ex.size > 1) {
      const words = [...new Set(rs.flatMap(r => r.extras))].filter(w => !rs.every(r => r.extras.includes(w)));
      return { why: "«" + words.join("»، «") + "» فقط در بعضی از شرح‌ها آمده است", whyEn: "Only some descriptions say " + words.join(", ") };
    }
    const kinds = new Set(rs.flatMap(r => r.kinds));
    if (kinds.has("photo sensor") || kinds.has("proximity sensor")) kinds.delete("sensor");
    if (kinds.size > 1) return { why: "شرح‌ها دو نوع کالای متفاوت را می‌گویند", whyEn: "The descriptions name different kinds of item" };
    const odd = rs.some(r => !r.kinds.length) && [...kinds].some(k => !(WORDS.usual[rs[0].brand] || []).includes(k));
    if (odd) return { why: "فقط بعضی از شرح‌ها نوع کالا را گفته‌اند و با کار معمول این سازنده نمی‌خواند", whyEn: "Only some descriptions name the kind of item, and it is not what this manufacturer usually makes" };
    if (new Set(rs.map(r => r.cuts).filter(Boolean)).size > 1) return { why: "جداکننده‌های شماره در جای متفاوتی آمده‌اند", whyEn: "The number is split in different places" };
    return null;
  }

  // Read one description. identified is true only when one brand and one part number are written.
  function read(desc) {
    const brands = brandsIn(desc);
    const aliasSet = new Set();
    for (const b of brands) for (const a of BRANDS[b]) aliasSet.add(norm(a).toUpperCase());
    const pns = partNumbers(desc, aliasSet);
    let why = "", whyEn = "";
    if (!brands.length) { why = "نام سازنده در شرح نیامده است"; whyEn = "No manufacturer named"; }
    else if (brands.length > 1) { why = "چند سازنده در شرح آمده است: " + brands.join("، "); whyEn = "More than one manufacturer: " + brands.join(", "); }
    else if (!pns.length) { why = "شمارهٔ قطعه در شرح نیامده است"; whyEn = "No part number written"; }
    else if (pns.length > 1) { why = "چند شماره در شرح آمده است: " + pns.map(p => p.text).join("، "); whyEn = "More than one number: " + pns.map(p => p.text).join(", "); }
    const identified = !why;
    const more = identified ? leftovers(desc, brands[0], pns[0]) : { kinds: [], extras: [] };
    return {
      kinds: more.kinds, extras: more.extras, cuts: identified ? pns[0].cuts : "",
      brand: brands.length === 1 ? brands[0] : "",
      pn: pns.length === 1 ? pns[0].text : "",
      key: identified ? brands[0] + "|" + pns[0].key : "",
      identified, why, whyEn,
    };
  }

  // Strip known suffixes, so 6205-2RS and 6205-2RS C3 share a base and can be shown side by side.
  function base(k) {
    let pn = k.split("|")[1] || "";
    let changed = true;
    while (changed) {
      changed = false;
      for (const m of ["2RS1", "2RSR", "2RS", "2ZR", "2Z", "ZZ", "DDU", "C2", "C3", "C4", "P5", "P6"]) {
        if (pn.length > m.length + 3 && pn.endsWith(m)) { pn = pn.slice(0, -m.length); changed = true; break; }
      }
    }
    return k.split("|")[0] + "|" + pn;
  }

  // rows: [{plant, code, desc, qty, price}] -> the report.
  function analyse(rows) {
    const reads = rows.map(r => read(r.desc));
    const byKey = new Map();
    // Items are first split by their remaining words, so 24 V and 220 V versions land apart.
    reads.forEach((r, i) => {
      if (!r.identified) return;
      const k = r.key + "|" + r.extras.join(" ");
      if (!byKey.has(k)) byKey.set(k, []);
      byKey.get(k).push(i);
    });
    const groups = [];
    for (const [k, idx] of byKey) {
      if (idx.length < 2) continue;
      if (clash(idx.map(i => reads[i]))) continue;
      const plants = new Set(idx.map(i => rows[i].plant || ""));
      const codes = new Set(idx.map(i => (rows[i].plant || "") + "\u0000" + (rows[i].code || i)));
      if (codes.size < 2) continue; // the same code listed twice is one item, not a duplicate
      const value = idx.reduce((s, i) => s + (num(rows[i].qty) * num(rows[i].price) || 0), 0);
      const qty = idx.reduce((s, i) => s + (num(rows[i].qty) || 0), 0);
      groups.push({ key: k, brand: k.split("|")[0], pn: reads[idx[0]].pn, idx, crossPlant: plants.size > 1, plants: plants.size, value, qty });
    }
    groups.sort((a, b) => (b.value - a.value) || (b.idx.length - a.idx.length));
    // Near misses: same brand and base number, different suffix. Shown, never merged.
    const byBase = new Map();
    for (const [k, idx] of byKey) { const b = base(k); if (!byBase.has(b)) byBase.set(b, []); byBase.get(b).push({ key: k, idx }); }
    const nearMisses = [...byBase.values()].filter(v => v.length > 1).map(v => v.map(x => ({ key: x.key, pn: [reads[x.idx[0]].pn, ...reads[x.idx[0]].extras].join(" "), idx: x.idx })));
    const review = reads.map((r, i) => r.identified ? null : i).filter(i => i !== null);
    return { reads, groups, nearMisses, review };
  }

  // Judge two descriptions: "same", "different", or "engineer" when the rules cannot be sure.
  function compare(a, b) {
    const x = read(a), y = read(b);
    let verdict = "same", why = "سازنده، شمارهٔ کامل و بقیهٔ شرح یکی است", whyEn = "Manufacturer, full number and the remaining words agree";
    if (!x.identified || !y.identified) { const z = x.identified ? y : x; verdict = "engineer"; why = z.why; whyEn = z.whyEn; }
    else if (x.brand !== y.brand) { verdict = "different"; why = "سازنده فرق دارد: " + x.brand + " و " + y.brand; whyEn = "Different manufacturers: " + x.brand + ", " + y.brand; }
    else if (x.key !== y.key) { verdict = "different"; why = "شمارهٔ قطعه فرق دارد: " + x.pn + " و " + y.pn; whyEn = "Different part numbers: " + x.pn + ", " + y.pn; }
    else { const c = clash([x, y]); if (c) { verdict = "engineer"; why = c.why; whyEn = c.whyEn; } }
    return { verdict, why, whyEn, a: x, b: y };
  }

  function num(v) {
    if (v == null || v === "") return 0;
    if (typeof v === "number") return v;
    const n = Number(norm(v).replace(/[٬,\s]/g, "").replace("٫", "."));
    return isFinite(n) ? n : 0;
  }

  const api = { BRANDS, norm, expand, brandsIn, partNumbers, read, analyse, compare, base, num };
  if (typeof module === "object" && module.exports) module.exports = api;
  else root.Rules = api;
})(this);
