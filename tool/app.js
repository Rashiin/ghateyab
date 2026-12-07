// The page: read the file in the browser, let the user pick columns, show the report.
// Nothing here makes a network request with the user's data.
(function () {
  "use strict";
  const $ = s => document.querySelector(s);
  // The same code serves the Persian page and the English one; the page's lang attribute decides.
  const EN = document.documentElement.lang === "en";
  const t = (faText, enText) => EN ? enText : faText;
  const FA = "۰۱۲۳۴۵۶۷۸۹";
  const fa = x => EN ? String(x) : String(x).replace(/\d/g, d => FA[d]);
  const dot = x => EN ? x : x.replace(".", "٫");
  const sep = n => EN ? Math.round(n).toLocaleString("en-US") : fa(Math.round(n).toLocaleString("en-US")).replace(/,/g, "٬");
  // Big sums read better short: «۱۸٫۰۵ میلیارد», «18.05 billion». The unit is whatever the file uses.
  const big = n => n >= 1e9 ? dot(fa((n / 1e9).toFixed(2).replace(/\.?0+$/, ""))) + t(" میلیارد", " billion") : n >= 1e6 ? dot(fa((n / 1e6).toFixed(1).replace(/\.0$/, ""))) + t(" میلیون", " million") : sep(n);
  const esc = s => String(s == null ? "" : s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ---------- reading files ----------

  async function inflate(bytes) {
    const ds = new DecompressionStream("deflate-raw");
    const out = new Response(new Blob([bytes]).stream().pipeThrough(ds));
    return new Uint8Array(await out.arrayBuffer());
  }

  // A minimal ZIP reader: enough for the parts of an .xlsx file.
  async function unzip(buf) {
    const dv = new DataView(buf), u8 = new Uint8Array(buf);
    let eocd = -1;
    for (let i = u8.length - 22; i >= Math.max(0, u8.length - 65557); i--) if (dv.getUint32(i, true) === 0x06054b50) { eocd = i; break; }
    if (eocd < 0) throw new Error(t("فایل اکسل معتبر نیست", "This is not a valid Excel file"));
    const n = dv.getUint16(eocd + 10, true);
    let p = dv.getUint32(eocd + 16, true);
    const files = {};
    const dec = new TextDecoder();
    for (let k = 0; k < n; k++) {
      const method = dv.getUint16(p + 10, true), csize = dv.getUint32(p + 20, true);
      const nlen = dv.getUint16(p + 28, true), xlen = dv.getUint16(p + 30, true), clen = dv.getUint16(p + 32, true);
      const local = dv.getUint32(p + 42, true);
      const name = dec.decode(u8.subarray(p + 46, p + 46 + nlen));
      p += 46 + nlen + xlen + clen;
      files[name] = { method, csize, local };
    }
    return async name => {
      const f = files[name];
      if (!f) return null;
      const ln = dv.getUint16(f.local + 26, true), lx = dv.getUint16(f.local + 28, true);
      const start = f.local + 30 + ln + lx;
      const data = u8.subarray(start, start + f.csize);
      const raw = f.method === 0 ? data : await inflate(data);
      return new TextDecoder().decode(raw);
    };
  }

  const xml = s => new DOMParser().parseFromString(s, "application/xml");
  const colIndex = ref => { let n = 0; for (const ch of ref.replace(/\d+/g, "")) n = n * 26 + ch.charCodeAt(0) - 64; return n - 1; };

  async function readXlsx(buf) {
    const get = await unzip(buf);
    const wb = xml(await get("xl/workbook.xml"));
    const first = wb.getElementsByTagName("sheet")[0];
    const rid = first.getAttribute("r:id") || first.getAttributeNS("http://schemas.openxmlformats.org/officeDocument/2006/relationships", "id");
    let path = "xl/worksheets/sheet1.xml";
    const relsTxt = await get("xl/_rels/workbook.xml.rels");
    if (relsTxt) for (const r of xml(relsTxt).getElementsByTagName("Relationship")) {
      if (r.getAttribute("Id") === rid) { const t = r.getAttribute("Target"); path = t.startsWith("/") ? t.slice(1) : "xl/" + t.replace(/^\.\//, ""); }
    }
    const ssTxt = await get("xl/sharedStrings.xml");
    const ss = ssTxt ? [...xml(ssTxt).getElementsByTagName("si")].map(si => [...si.getElementsByTagName("t")].map(t => t.textContent).join("")) : [];
    const sheet = xml(await get(path));
    const rows = [];
    for (const row of sheet.getElementsByTagName("row")) {
      const r = [];
      let auto = 0;
      for (const c of row.getElementsByTagName("c")) {
        const ref = c.getAttribute("r");
        const ci = ref ? colIndex(ref) : auto;
        auto = ci + 1;
        const t = c.getAttribute("t");
        const v = c.getElementsByTagName("v")[0];
        let val = "";
        if (t === "s" && v) val = ss[+v.textContent] || "";
        else if (t === "inlineStr") val = [...c.getElementsByTagName("t")].map(x => x.textContent).join("");
        else if (v) val = v.textContent;
        r[ci] = val;
      }
      rows.push(Array.from(r, x => x == null ? "" : x));
    }
    return rows;
  }

  function decodeText(buf) {
    try { return new TextDecoder("utf-8", { fatal: true }).decode(buf).replace(/^﻿/, ""); }
    catch (e) { return new TextDecoder("windows-1256").decode(buf); } // older Persian Excel exports
  }

  function readCsv(text) {
    const firstLine = text.split(/\r?\n/, 1)[0];
    const delim = [",", ";", "\t"].map(d => [d, firstLine.split(d).length]).sort((a, b) => b[1] - a[1])[0][0];
    const rows = [];
    let row = [], cell = "", q = false;
    for (let i = 0; i < text.length; i++) {
      const ch = text[i];
      if (q) {
        if (ch === '"' && text[i + 1] === '"') { cell += '"'; i++; }
        else if (ch === '"') q = false;
        else cell += ch;
      } else if (ch === '"') q = true;
      else if (ch === delim) { row.push(cell); cell = ""; }
      else if (ch === "\n" || ch === "\r") {
        if (ch === "\r" && text[i + 1] === "\n") i++;
        row.push(cell); rows.push(row); row = []; cell = "";
      } else cell += ch;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    return rows;
  }

  // ---------- columns ----------

  const FIELDS = [
    { id: "desc", label: t("شرح کالا", "Description"), need: true, hints: ["شرح", "نام کالا", "عنوان", "description", "desc", "item name", "material description", "short text", "descripción", "descripcion", "bezeichnung", "beschreibung", "نام قطعه", "کالا"] },
    { id: "code", label: t("کد کالا", "Item code"), hints: ["کد", "شماره کالا", "شماره قطعه", "code", "código", "codigo", "material", "part no", "item", "artikel", "شماره فنی", "شناسه"] },
    { id: "plant", label: t("انبار یا کارخانه", "Plant or warehouse"), hints: ["کارخانه", "انبار", "سایت", "واحد", "plant", "site", "warehouse", "store", "planta", "almacén", "almacen", "werk", "lager"] },
    { id: "qty", label: t("موجودی", "Stock"), hints: ["موجودی", "تعداد", "stock", "qty", "quantity", "on hand", "existencias", "cantidad", "bestand", "menge"] },
    { id: "price", label: t("قیمت واحد", "Unit price"), hints: ["قیمت", "فی", "بها", "price", "cost", "precio", "coste", "preis", "unit"] },
  ];

  function headerRow(rows) {
    let best = 0, bestN = -1;
    for (let i = 0; i < Math.min(rows.length, 15); i++) {
      const n = rows[i].filter(c => String(c).trim()).length;
      if (n > bestN) { best = i; bestN = n; }
    }
    return best;
  }

  function guess(headers) {
    const used = new Set(), out = {};
    for (const f of FIELDS) {
      let pick = -1;
      for (const h of f.hints) {
        pick = headers.findIndex((x, i) => !used.has(i) && Rules.norm(x).toLowerCase().includes(h));
        if (pick >= 0) break;
      }
      if (pick >= 0) used.add(pick);
      out[f.id] = pick;
    }
    if (out.desc < 0) { // the column with the longest text is most likely the description
      let best = -1, len = 0;
      headers.forEach((_, i) => { if (used.has(i)) return; const l = state.body.slice(0, 50).reduce((s, r) => s + String(r[i] || "").length, 0); if (l > len) { len = l; best = i; } });
      out.desc = best;
    }
    return out;
  }

  // ---------- state and flow ----------

  const state = { name: "", headers: [], body: [], map: {}, rows: [], report: null };

  async function loadFile(file) {
    showError("");
    try {
      const buf = await file.arrayBuffer();
      let rows;
      if (/\.xlsx$/i.test(file.name)) rows = await readXlsx(buf);
      else if (/\.(csv|txt|tsv)$/i.test(file.name)) rows = readCsv(decodeText(buf));
      else if (/\.xls$/i.test(file.name)) throw new Error(t("فایل xls قدیمی است. در اکسل با «Save As» آن را xlsx یا csv ذخیره کنید.", "Old .xls files are not supported. Save it as .xlsx or .csv in Excel."));
      else throw new Error(t("فقط فایل xlsx یا csv", "Only .xlsx or .csv files"));
      setRows(file.name, rows);
    } catch (e) { showError(e.message || String(e)); }
  }

  function setRows(name, rows) {
    rows = rows.filter(r => r.some(c => String(c).trim()));
    if (rows.length < 2) throw new Error(t("فایل خالی است یا فقط یک سطر دارد", "The file is empty or has a single row"));
    const h = headerRow(rows);
    state.name = name;
    state.headers = rows[h].map((x, i) => String(x).trim() || t("ستون ", "Column ") + fa(i + 1));
    state.body = rows.slice(h + 1);
    state.map = guess(state.headers);
    renderMap();
  }

  function renderMap() {
    $("#file-name").textContent = state.name + " · " + fa(state.body.length) + t(" ردیف", " rows");
    const opts = i => `<option value="-1">${t("ندارد", "None")}</option>` + state.headers.map((h, k) => `<option value="${k}"${k === i ? " selected" : ""}>${esc(h)}</option>`).join("");
    $("#map-fields").innerHTML = FIELDS.map(f => `<label><span>${f.label}${f.need ? " *" : ""}</span><select data-f="${f.id}">${opts(state.map[f.id])}</select></label>`).join("");
    $("#map").hidden = false;
    $("#report").hidden = true;
    $("#map").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function run() {
    document.querySelectorAll("#map-fields select").forEach(s => state.map[s.dataset.f] = +s.value);
    if (state.map.desc < 0) { showError(t("ستون شرح کالا را انتخاب کنید", "Choose the description column")); return; }
    showError("");
    const m = state.map, cell = (r, i) => i >= 0 ? String(r[i] == null ? "" : r[i]).trim() : "";
    state.rows = state.body.map(r => ({ plant: cell(r, m.plant), code: cell(r, m.code), desc: cell(r, m.desc), qty: cell(r, m.qty), price: cell(r, m.price) }))
      .filter(r => r.desc);
    state.report = Rules.analyse(state.rows);
    renderReport();
  }

  // ---------- report ----------

  function renderReport() {
    const { rows } = state, rep = state.report;
    const hasPlant = state.map.plant >= 0, hasValue = state.map.qty >= 0 && state.map.price >= 0;
    const ident = rep.reads.filter(r => r.identified).length;
    const cross = rep.groups.filter(g => g.crossPlant);
    const dupGroups = rep.groups.filter(g => {
      const per = {}; for (const i of g.idx) { const p = rows[i].plant; (per[p] = per[p] || new Set()).add(rows[i].code || i); }
      return Object.values(per).some(s => s.size > 1);
    });
    const value = rep.groups.reduce((s, g) => s + g.value, 0);
    const cards = [
      [fa(rows.length), t("قلم بررسی شد", "items checked"), t(`${fa(Math.round(100 * ident / rows.length))}٪ شناسایی شد`, `${Math.round(100 * ident / rows.length)}% identified`)],
      hasPlant ? [fa(cross.length), t("قطعهٔ مشترک بین انبارها", "parts shared across plants"), t("در بیش از یک انبار", "held in more than one plant")] : null,
      [fa(dupGroups.length), t("قطعه با چند کد در یک انبار", "parts with several codes in one plant"), t("یک قطعه، چند بار کدگذاری", "one part, coded more than once")],
      hasValue ? [big(value), t("موجودی این قطعه‌ها", "stock value of these parts"), t("به واحد قیمت فایل شما", "in your file\u2019s currency")] : null,
      [fa(rep.review.length), t("قلم برای بررسی مهندس", "items for an engineer"), t("شرح کافی نیست؛ یکی نشد", "description too thin; never grouped")],
    ].filter(Boolean);
    $("#cards").innerHTML = cards.map(([n, t, s]) => `<div class="card stat"><div class="n">${n}</div><div class="t">${t}</div><div class="s">${s}</div></div>`).join("");

    const row = i => `<tr><td>${esc(rows[i].plant)}</td><td class="ltr">${esc(rows[i].code)}</td><td>${esc(rows[i].desc)}</td><td class="num">${rows[i].qty ? fa(rows[i].qty) : ""}</td></tr>`;
    const head = `<tr><th>${t("انبار", "Plant")}</th><th>${t("کد", "Code")}</th><th>${t("شرح انباردار", "Storekeeper\u2019s description")}</th><th class="num">${t("موجودی", "Stock")}</th></tr>`;
    const groupHtml = g => `<details class="grp"><summary><b class="ltr">${esc(g.brand)} · ${esc(g.pn)}</b><span>${t(fa(g.idx.length) + " قلم", g.idx.length + " items")}${g.plants > 1 ? t(" در " + fa(g.plants) + " انبار", " in " + g.plants + " plants") : ""}${hasValue && g.value ? " · " + big(g.value) : ""}</span></summary><div class="tw"><table>${head}${g.idx.map(row).join("")}</table></div></details>`;
    const LIMIT = 150;
    $("#groups").innerHTML = rep.groups.length
      ? rep.groups.slice(0, LIMIT).map(groupHtml).join("") + (rep.groups.length > LIMIT ? `<p class="muted">${t(fa(LIMIT) + " گروه اول نشان داده شد. همه در فایل خروجی هست.", "Showing the first " + LIMIT + " groups. The export has all of them.")}</p>` : "")
      : `<p class="muted">${t("در این فهرست قطعهٔ مشترک یا تکراری با سازنده و شمارهٔ کامل پیدا نشد.", "No shared or duplicate part with a manufacturer and a full part number was found in this list.")}</p>`;
    $("#n-groups").textContent = fa(rep.groups.length);

    $("#near").innerHTML = rep.nearMisses.length
      ? rep.nearMisses.slice(0, 40).map(v => `<div class="near">${v.map(x => `<span class="ltr chip">${esc(x.key.split("|")[0])} ${esc(x.pn)}</span>`).join('<span class="neq">≠</span>')}</div>`).join("")
      : `<p class="muted">${t("موردی نبود.", "None.")}</p>`;
    $("#n-near").textContent = fa(rep.nearMisses.length);

    $("#review").innerHTML = rep.review.length
      ? `<div class="tw"><table><tr><th>${t("کد", "Code")}</th><th>${t("شرح", "Description")}</th><th>${t("چرا یکی نشد", "Why it was left out")}</th></tr>${rep.review.slice(0, 200).map(i => `<tr><td class="ltr">${esc(rows[i].code)}</td><td>${esc(rows[i].desc)}</td><td class="muted">${esc(EN ? rep.reads[i].whyEn : rep.reads[i].why)}</td></tr>`).join("")}</table></div>`
      : `<p class="muted">${t("همهٔ اقلام شناسایی شد.", "Every item was identified.")}</p>`;
    $("#n-review").textContent = fa(rep.review.length);

    $("#report").hidden = false;
    $("#report").scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function exportCsv() {
    const { rows } = state, rep = state.report;
    const gid = new Map();
    rep.groups.forEach((g, k) => g.idx.forEach(i => gid.set(i, k + 1)));
    const q = s => '"' + String(s == null ? "" : s).replace(/"/g, '""') + '"';
    const lines = [(EN ? ["Group", "Plant", "Code", "Description", "Stock", "Unit price", "Manufacturer", "Part number", "Status"] : ["گروه", "انبار", "کد", "شرح", "موجودی", "قیمت واحد", "سازنده", "شمارهٔ قطعه", "وضعیت"]).map(q).join(",")];
    rows.forEach((r, i) => {
      const rd = rep.reads[i];
      lines.push([gid.get(i) || "", r.plant, r.code, r.desc, r.qty, r.price, rd.brand, rd.pn, rd.identified ? (gid.has(i) ? t("مشترک یا تکراری", "Shared or duplicate") : t("شناسایی شد", "Identified")) : (EN ? rd.whyEn : rd.why)].map(q).join(","));
    });
    const blob = new Blob(["﻿" + lines.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "ghateyab-report.csv";
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  }

  function showError(msg) { const e = $("#error"); e.textContent = msg; e.hidden = !msg; }

  // ---------- wiring ----------

  const input = $("#file");
  input.addEventListener("change", () => input.files[0] && loadFile(input.files[0]));
  const drop = $("#drop");
  ["dragenter", "dragover"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.add("over"); }));
  ["dragleave", "drop"].forEach(ev => drop.addEventListener(ev, e => { e.preventDefault(); drop.classList.remove("over"); }));
  drop.addEventListener("drop", e => e.dataTransfer.files[0] && loadFile(e.dataTransfer.files[0]));
  $("#sample").addEventListener("click", async () => {
    showError("");
    try {
      const res = await fetch("sample.csv");
      setRows(t("دادهٔ نمونه، پنج کارخانهٔ ساختگی", "Sample data, three made-up plants"), readCsv(decodeText(await res.arrayBuffer())));
      run();
    } catch (e) { showError(t("بارگذاری دادهٔ نمونه نشد", "The sample could not be loaded")); }
  });
  $("#run").addEventListener("click", run);
  $("#export").addEventListener("click", exportCsv);
})();
