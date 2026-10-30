"""Write the three-year financial forecast: deck/ghateyab_finance.xlsx and runs/finance.json.

Every figure in the workbook is a formula over the assumptions sheet, so a reader can change an
assumption and see the plan move. The workbook also carries each formula's value, computed here
by evaluating the same formula, so it shows numbers in viewers that do not recalculate. The deck
reads runs/finance.json, which holds those same values.

The assumptions are ours and unsourced. The sheet says so next to each one.
"""
import json
import re
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.build_deck import FUNDS  # noqa: E402

A = "فرض‌ها"
P = "پیش‌بینی سه‌ساله"
V = "ارزش برای مشتری"
U = "مصرف سرمایه"

# (key, label, value, kind, note). kind: money, pct, count, decimal.
ASSUMPTIONS = [
    ("price", "اشتراک سالانهٔ هر سایت در سال ۱", 80_000_000, "money", "فرض ما؛ پایلوت آن را با صرفه‌جویی واقعی می‌سنجد"),
    ("price_growth", "افزایش سالانهٔ قیمت", 0.30, "pct", "فرض ما، نزدیک تورم؛ همه‌چیز به تومان جاری است"),
    ("setup", "هزینهٔ راه‌اندازی هر سایت جدید در سال ۱", 60_000_000, "money", "فرض ما؛ اتصال به انبار و پاک‌سازی اولیهٔ شرح‌ها"),
    ("sites1", "سایت فعال در پایان سال ۱", 8, "count", "۳ سایت پایلوت و ۵ سایت پس از قرارداد ماه ۷"),
    ("sites2", "سایت فعال در پایان سال ۲", 20, "count", "فرض ما؛ همه درون گروه گلرنگ"),
    ("sites3", "سایت فعال در پایان سال ۳", 40, "count", "فرض ما؛ شامل نخستین مشتریان بیرون از گروه"),
    ("billed1", "سهم سال ۱ که صورت‌حساب می‌شود", 0.5, "pct", "شش ماه پایلوت بدون هزینه برای گروه"),
    ("fte_cost", "هزینهٔ سالانهٔ هر نیروی تمام‌وقت در سال ۱", 360_000_000, "money", "برآورد ما با بیمه و مزایا"),
    ("cost_growth", "افزایش سالانهٔ هزینه‌ها", 0.30, "pct", "فرض ما، نزدیک تورم"),
    ("fte1", "نیروی تمام‌وقت در سال ۱", 2.5, "decimal", "بنیان‌گذار، مهندس نرم‌افزار، کارشناس نگهداری نیمه‌وقت"),
    ("fte2", "نیروی تمام‌وقت در سال ۲", 5, "decimal", "فرض ما"),
    ("fte3", "نیروی تمام‌وقت در سال ۳", 8, "decimal", "فرض ما"),
    ("sales_share", "فروش و بازاریابی، سهم از درآمد", 0.10, "pct", "فرض ما"),
    ("ga", "هزینهٔ اداری، حقوقی و حسابرسی در سال ۱", 150_000_000, "money", "برآورد ما"),
    ("pilot_hw", "سخت‌افزار استنتاج برای پایلوت", 200_000_000, "money", "همان رقم برنامهٔ مصرف سرمایه؛ بعد از آن سرور را مشتری می‌دهد"),
    ("pilot_int", "اتصال به انبار و ERP و آزمون امنیت", 100_000_000, "money", "همان رقم برنامهٔ مصرف سرمایه"),
    ("invest", "سرمایهٔ REASON", 1_000_000_000, "money", "طبق فراخوان، در برابر ۱۵٪ سهام"),
    ("pilot_sites", "سایت‌های پایلوت، بدون هزینهٔ راه‌اندازی", 3, "count", "طبق برنامهٔ پایلوت"),
]
COLS = "BCD"


class Sheet:
    def __init__(self, name: str, widths: dict[str, int]):
        self.name, self.widths, self.cells = name, widths, {}

    def put(self, ref: str, value, style: int = 0):
        self.cells[ref] = (value, style)


def _ref(col: str, row: int) -> str:
    return f"{col}{row}"


def build_sheets():
    a = Sheet(A, {"A": 44, "B": 18, "C": 62})
    a.put("A1", "فرض‌های برنامهٔ مالی قطعه‌یاب", 1)
    a.put("A2", "خانه‌های زرد را تغییر دهید؛ بقیهٔ کتاب کار از همین‌ها حساب می‌شود.", 0)
    a.put("A4", "فرض", 1), a.put("B4", "مقدار", 1), a.put("C4", "توضیح", 1)
    at = {}
    for n, (key, label, value, kind, note) in enumerate(ASSUMPTIONS, 5):
        a.put(f"A{n}", label)
        a.put(f"B{n}", value, {"money": 5, "pct": 6, "count": 11, "decimal": 7}[kind])
        a.put(f"C{n}", note)
        at[key] = f"'{A}'!$B${n}"

    p = Sheet(P, {"A": 40, "B": 20, "C": 20, "D": 20})
    p.put("A1", "پیش‌بینی سه‌ساله · تومان جاری", 1)
    for c, y in zip(COLS, ("سال ۱", "سال ۲", "سال ۳")):
        p.put(f"{c}2", y, 1)
    rows = {}

    def line(r: int, label: str, formulas: list[str], style: int = 2, key: str | None = None):
        p.put(f"A{r}", label, 1 if style == 3 else 0)
        for c, f in zip(COLS, formulas):
            p.put(f"{c}{r}", "=" + f, style)
        if key:
            rows[key] = r

    line(3, "سایت فعال در پایان سال", [at["sites1"], at["sites2"], at["sites3"]], 8, "sites")
    line(4, "سایت جدید در سال", ["B3", "C3-B3", "D3-C3"], 8, "new")
    line(5, "اشتراک سالانهٔ هر سایت", [at["price"], f"B5*(1+{at['price_growth']})", f"C5*(1+{at['price_growth']})"])
    line(6, "درآمد اشتراک", [f"B3*B5*{at['billed1']}", "C3*C5", "D3*D5"], 2, "subs")
    line(7, "هزینهٔ راه‌اندازی هر سایت", [at["setup"], f"B7*(1+{at['price_growth']})", f"C7*(1+{at['price_growth']})"])
    line(8, "درآمد راه‌اندازی، سایت‌های پایلوت رایگان", [f"(B4-{at['pilot_sites']})*B7", "C4*C7", "D4*D7"], 2, "setup")
    line(9, "جمع درآمد", ["B6+B8", "C6+C8", "D6+D8"], 3, "revenue")
    line(11, "نیروی تمام‌وقت", [at["fte1"], at["fte2"], at["fte3"]], 9)
    line(12, "هزینهٔ هر نیرو", [at["fte_cost"], f"B12*(1+{at['cost_growth']})", f"C12*(1+{at['cost_growth']})"])
    line(13, "هزینهٔ تیم", ["B11*B12", "C11*C12", "D11*D12"], 2, "team")
    line(14, "فروش و بازاریابی", [f"B9*{at['sales_share']}", f"C9*{at['sales_share']}", f"D9*{at['sales_share']}"], 2, "sales")
    line(15, "اداری، حقوقی و حسابرسی", [at["ga"], f"B15*(1+{at['cost_growth']})", f"C15*(1+{at['cost_growth']})"], 2, "ga")
    line(16, "سخت‌افزار و اتصال پایلوت", [f"{at['pilot_hw']}+{at['pilot_int']}", "0", "0"], 2, "pilot")
    line(17, "جمع هزینه", ["SUM(B13:B16)", "SUM(C13:C16)", "SUM(D13:D16)"], 3, "cost")
    line(19, "سود یا زیان عملیاتی", ["B9-B17", "C9-C17", "D9-D17"], 3, "profit")
    line(20, "سرمایهٔ ورودی", [at["invest"], "0", "0"], 2, "invest")
    line(21, "ماندهٔ نقد پایان سال", ["B20+B19", "B21+C19+C20", "C21+D19+D20"], 3, "cash")
    p.put("A23", "اگر ماندهٔ نقد منفی شود، پیش از آن دور بعدی سرمایه لازم است. همهٔ ارقام فرض‌اند و پایلوت آن‌ها را اصلاح می‌کند.")

    v = Sheet(V, {"A": 62, "B": 24, "C": 40})
    v.put("A1", "ارزشی که دموی ساختگی اندازه گرفت", 1)
    v.put("A2", "این ارقام از runs/summary.json می‌آیند و روی پنج کارخانهٔ ساختگی‌اند، نه دادهٔ گلرنگ.")

    u = Sheet(U, {"A": 62, "B": 12, "C": 18})
    u.put("A1", "مصرف سرمایهٔ REASON در شش ماه", 1)
    u.put("A3", "مصرف", 1), u.put("B3", "سهم", 1), u.put("C3", "میلیون تومان", 1)
    for n, (name, m) in enumerate(FUNDS, 4):
        u.put(f"A{n}", name), u.put(f"C{n}", m, 2), u.put(f"B{n}", f"=C{n}/C{4 + len(FUNDS)}", 4)
    t = 4 + len(FUNDS)
    u.put(f"A{t}", "جمع", 1), u.put(f"C{t}", f"=SUM(C4:C{t - 1})", 3), u.put(f"B{t}", f"=C{t}/C{t}", 4)
    return [a, p, v, u], rows


def fill_value(v: Sheet, summary: dict, cash_rows: dict):
    g = summary["runs"]["ghateyab"]
    st = summary["stock"]["policies"]
    rows = [
        ("خرید قابل پوشش از مازاد کارخانهٔ دیگر، درخواست‌های باز", g["safe_buy_value"], "یک نوبت بررسی همهٔ فهرست‌ها"),
        ("درخواست‌های خرید این هفته که از انبار گروه پوشش داده شد", g["requests"]["right_value"], "یک هفته"),
        ("میانگین سرمایهٔ خوابیده در قطعات، پیش‌بینی جداگانهٔ هر کارخانه", st["site"]["avg_stock_value"], "۲۴ ماه آینده"),
        ("میانگین سرمایهٔ خوابیده در قطعات، موجودی مشترک قطعه‌یاب", st["pooled_ghateyab"]["avg_stock_value"], "۲۴ ماه آینده"),
    ]
    v.put("A4", "یافته", 1), v.put("B4", "تومان", 1), v.put("C4", "دوره", 1)
    for n, (label, val, period) in enumerate(rows, 5):
        v.put(f"A{n}", label), v.put(f"B{n}", val, 2), v.put(f"C{n}", period)
    v.put("A9", "سرمایهٔ آزادشده با موجودی مشترک", 1), v.put("B9", "=B7-B8", 3)
    v.put("A10", "اشتراک سالانهٔ همان پنج سایت در سال ۱", 0)
    v.put("B10", f"=5*'{A}'!$B$5", 2)
    v.put("A11", "خرید قابل پوشش به اشتراک سالانه", 0), v.put("B11", "=B5/B10", 10)


# Evaluate the formulas we wrote, so the workbook carries values and the deck can use them.
_REF = re.compile(r"(?:'([^']+)'!)?\$?([A-Z])\$?(\d+)")


def evaluate(sheets: list[Sheet]) -> dict:
    book = {s.name: s for s in sheets}
    vals: dict[tuple, float] = {}

    def get(sheet: str, ref: str):
        key = (sheet, ref)
        if key in vals:
            return vals[key]
        raw = book[sheet].cells.get(ref, (0, 0))[0]
        if isinstance(raw, str) and raw.startswith("="):
            expr = raw[1:]

            def rng(m):
                c1, r1, c2, r2 = m.group(1), int(m.group(2)), m.group(3), int(m.group(4))
                return "(" + "+".join(f"{c}{r}" for c in "ABCD" if c1 <= c <= c2 for r in range(r1, r2 + 1)) + ")"

            expr = re.sub(r"SUM\(([A-Z])(\d+):([A-Z])(\d+)\)", rng, expr)
            expr = _REF.sub(lambda m: repr(get(m.group(1) or sheet, f"{m.group(2)}{m.group(3)}")), expr)
            val = eval(expr, {"__builtins__": {}})  # only numbers and operators remain
        elif isinstance(raw, (int, float)):
            val = raw
        else:
            val = 0
        vals[key] = val
        return val

    for s in sheets:
        for ref, (raw, _) in s.cells.items():
            if isinstance(raw, str) and raw.startswith("="):
                get(s.name, ref)
    return vals


STYLES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<numFmts count="3"><numFmt numFmtId="164" formatCode="#,##0"/><numFmt numFmtId="165" formatCode="0%"/><numFmt numFmtId="166" formatCode="0.0"/></numFmts>
<fonts count="3"><font><sz val="11"/><name val="Tahoma"/></font><font><b/><sz val="11"/><name val="Tahoma"/></font><font><sz val="11"/><color rgb="FF1F3FA8"/><name val="Tahoma"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FFFFF4C2"/></patternFill></fill></fills>
<borders count="1"><border/></borders>
<cellStyleXfs count="1"><xf/></cellStyleXfs>
<cellXfs count="12">
<xf/>
<xf fontId="1" applyFont="1"/>
<xf numFmtId="164" applyNumberFormat="1"/>
<xf numFmtId="164" fontId="1" applyNumberFormat="1" applyFont="1"/>
<xf numFmtId="165" applyNumberFormat="1"/>
<xf numFmtId="164" fontId="2" fillId="2" applyNumberFormat="1" applyFont="1" applyFill="1"/>
<xf numFmtId="165" fontId="2" fillId="2" applyNumberFormat="1" applyFont="1" applyFill="1"/>
<xf numFmtId="166" fontId="2" fillId="2" applyNumberFormat="1" applyFont="1" applyFill="1"/>
<xf numFmtId="1" applyNumberFormat="1"/>
<xf numFmtId="166" applyNumberFormat="1"/>
<xf numFmtId="166" fontId="1" applyNumberFormat="1" applyFont="1"/>
<xf numFmtId="1" fontId="2" fillId="2" applyNumberFormat="1" applyFont="1" applyFill="1"/>
</cellXfs>
</styleSheet>"""


def _sheet_xml(s: Sheet, vals: dict) -> str:
    by_row: dict[int, list] = {}
    for ref, cell in s.cells.items():
        m = re.fullmatch(r"([A-Z])(\d+)", ref)
        by_row.setdefault(int(m.group(2)), []).append((m.group(1), ref, cell))
    out = []
    for r in sorted(by_row):
        cs = []
        for _, ref, (v, st) in sorted(by_row[r]):
            if isinstance(v, str) and v.startswith("="):
                cs.append(f'<c r="{ref}" s="{st}"><f>{escape(v[1:])}</f><v>{vals[(s.name, ref)]}</v></c>')
            elif isinstance(v, (int, float)):
                cs.append(f'<c r="{ref}" s="{st}"><v>{v}</v></c>')
            else:
                cs.append(f'<c r="{ref}" s="{st}" t="inlineStr"><is><t>{escape(v)}</t></is></c>')
        out.append(f'<row r="{r}">{"".join(cs)}</row>')
    cols = "".join(f'<col min="{ord(c) - 64}" max="{ord(c) - 64}" width="{w}" customWidth="1"/>' for c, w in s.widths.items())
    return ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetViews><sheetView rightToLeft="1" workbookViewId="0"/></sheetViews>'
            f'<cols>{cols}</cols><sheetData>{"".join(out)}</sheetData></worksheet>')


def write_xlsx(path: Path, sheets: list[Sheet], vals: dict):
    n = len(sheets)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
                   + "".join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
                             for i in range(1, n + 1)) + "</Types>")
        z.writestr("_rels/.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
                   "</Relationships>")
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets>'
                   + "".join(f'<sheet name="{escape(s.name)}" sheetId="{i}" r:id="rId{i}"/>' for i, s in enumerate(sheets, 1))
                   + '</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                   '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   + "".join(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
                             for i in range(1, n + 1))
                   + f'<Relationship Id="rId{n + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
                   "</Relationships>")
        z.writestr("xl/styles.xml", STYLES)
        for i, s in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", _sheet_xml(s, vals))


def main():
    summary = json.loads((ROOT / "runs/summary.json").read_text(encoding="utf-8"))
    sheets, rows = build_sheets()
    fill_value(sheets[2], summary, rows)
    vals = evaluate(sheets)
    years = {k: [round(vals[(P, f"{c}{r}")]) for c in COLS] for k, r in rows.items()}
    out = {"years": years, "assumptions": {k: v for k, _, v, _, _ in ASSUMPTIONS},
           "freed_capital": round(vals[(V, "B9")])}
    (ROOT / "runs/finance.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    path = ROOT / "deck/ghateyab_finance.xlsx"
    write_xlsx(path, sheets, vals)
    for k in ("revenue", "cost", "profit", "cash"):
        print(f"{k:8}", " ".join(f"{v:>16,}" for v in years[k]))
    print(path, path.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
