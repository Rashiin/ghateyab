"""Fill the deck from runs/summary.json and print it to deck/ghateyab_deck.pdf with headless Chrome.

Every number on a slide that describes the prototype comes from a recorded run.
"""
import base64
import json
import math
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghateyab.text import fa_digits  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SANADSANJ = Path.home() / "Projects/sanadsanj/runs/summary.json"
SITE_PRICE = 80_000_000  # assumed yearly subscription per site, in toman; the slides say it is an assumption
DEMO_URL = "rashiin.github.io/ghateyab"
CLASS_FA = {"smooth": "منظم", "erratic": "نامنظم", "intermittent": "گاه‌به‌گاه", "lumpy": "کپه‌ای", "none": "بی‌مصرف"}

# Use of funds, in million toman. An estimate; the slide says so.
FUNDS = [
    ("تیم: بنیان‌گذار، یک مهندس نرم‌افزار، کارشناس نگهداری پاره‌وقت", 550),
    ("سخت‌افزار استنتاج محلی برای پایلوت", 200),
    ("اتصال به نرم‌افزار انبار و ERP، آزمون امنیت", 100),
    ("ثبت شرکت، حقوقی و حسابرسی", 50),
    ("ذخیرهٔ احتیاطی", 100),
]
LABELS = {"exact_text": "شرح یکسان", "fuzzy_text": "شباهت متن", "ghateyab": "قطعه‌یاب",
          "ghateyab_liar": "قطعه‌یاب با مدل دروغگو"}


def count(n: int) -> str:
    """A big-number count; a lone Persian zero reads as a dot, so zero is written out."""
    return fa_digits(n) if n else "صفر"


def big(n: int) -> str:
    """A money figure for a big-number tile: the number large, the unit small."""
    num, unit = toman(n).split(" ", 1)
    return f"{num} <small>{unit}</small>"


def toman(n: int) -> str:
    if n >= 1_000_000_000:
        return fa_digits(f"{n / 1e9:.2f}".rstrip("0").rstrip(".")).replace(".", "٫") + " میلیارد تومان"
    if n >= 1_000_000:
        return fa_digits(f"{n / 1e6:.1f}".removesuffix(".0")).replace(".", "٫") + " میلیون تومان"
    return fa_digits(f"{n:,}").replace(",", "٬") + " تومان"


def pct(x: float) -> str:
    return fa_digits(f"{x:g}").replace(".", "٫") + "٪"


def stock_chart(curve: dict) -> str:
    """Service against capital for the three policies, as an inline SVG."""
    W, H, L, R, T, B = 700, 380, 60, 20, 12, 48
    pts = [p for k in curve for p in curve[k]]
    x1 = math.ceil(max(p["avg_stock_value"] for p in pts) / 1e10) * 10
    y0 = math.floor(min(p["fill_pct"] for p in pts) / 10) * 10
    X = lambda v: L + v / x1 * (W - L - R)  # noqa: E731
    Y = lambda v: T + (100 - v) / (100 - y0) * (H - T - B)  # noqa: E731
    g = []
    for v in range(y0, 101, 10):
        g.append(f'<line x1="{L}" x2="{W - R}" y1="{Y(v):.1f}" y2="{Y(v):.1f}" stroke="#e1e5e2"/>'
                 f'<text x="{L - 10}" y="{Y(v) + 5:.1f}" text-anchor="end">{fa_digits(v)}٪</text>')
    for v in range(0, x1 + 1, 10):
        g.append(f'<text x="{X(v):.1f}" y="{H - B + 22}" text-anchor="middle">{fa_digits(v)}</text>')
    g.append(f'<text x="{(L + W - R) / 2}" y="{H - 6}" text-anchor="middle">میانگین سرمایهٔ خوابیده در قطعات، میلیارد تومان</text>')
    style = {"rule": ("#9a5b00", "قاعدهٔ رایج، ۱ تا ۱۲ ماه ذخیره"), "site": ("#4b4fb8", "پیش‌بینی هر کارخانه جدا"),
             "pooled": ("#0f6b55", "موجودی مشترک قطعه‌یاب")}
    for k, (color, label) in style.items():
        xy = [(X(p["avg_stock_value"] / 1e9), Y(p["fill_pct"])) for p in curve[k]]
        g.append(f'<polyline fill="none" stroke="{color}" stroke-width="3" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in xy)}"/>')
        g += [f'<circle cx="{a:.1f}" cy="{b:.1f}" r="5" fill="{color}"/>' for a, b in xy]
    legend = "".join(f'<span><i style="background:{c}"></i>{label}</span>' for c, label in style.values())
    return (f'<svg viewBox="0 0 {W} {H}" width="100%" style="font: 14px Vazirmatn; fill: #5d6762">' + "".join(g) +
            f'</svg><div class="legend">{legend}</div>')


def model_errors(run: dict, truth: dict, parts: dict) -> str:
    """What the real model got wrong on identifiable items, and what the checks did about it."""
    from ghateyab.engine import pn_key
    refused = accepted_wrong = brand_wrong = number_wrong = 0
    accepted = []
    ident = 0
    for iid, r in run["reads"].items():
        t = truth["items"][iid]
        if not t["identifiable"]:
            continue
        ident += 1
        p = parts[t["part"]]
        right = r["brand"] == p["brand"] and pn_key(r["part_number"]) == pn_key(p["part_number"])
        if right:
            continue
        if r["identified"]:
            accepted_wrong += 1
            accepted.append(iid)
        else:
            refused += 1
            brand_wrong += not r["brand_ok"]
            number_wrong += r["brand_ok"] and not r["pn_ok"]
    text = (f"مدل واقعی از {fa_digits(ident)} قلمِ قابل شناسایی، {fa_digits(refused + accepted_wrong)} قلم را نادرست خواند: "
            f"{fa_digits(brand_wrong)} بار سازنده و {fa_digits(number_wrong)} بار شماره یا پسوند. "
            f"کد {fa_digits(refused)} مورد را رد کرد، پس آن قلم‌ها پیدا نشدند ولی اشتباه هم یکی نشدند.")
    if accepted_wrong:
        grouped = {i for g in run["groups"] for i in g}
        merged = sum(1 for i in accepted if i in grouped)
        text += (f" {fa_digits(accepted_wrong)} خوانش نادرست از بررسی گذشت، چون هرچه مدل خوانده بود واقعاً در متن بود: "
                 + "، ".join(f"«{run['reads'][i]['part_number']}»" for i in accepted) + ". "
                 + ("با هیچ قلم دیگری یکی نشد." if not merged else
                    f"{fa_digits(merged)} مورد با قلم دیگری یکی شد و در جدول بالا شمرده شده است."))
    return text


def main():
    s = json.loads((ROOT / "runs/summary.json").read_text(encoding="utf-8"))
    fin = json.loads((ROOT / "runs/finance.json").read_text(encoding="utf-8"))
    truth = json.loads((ROOT / "data/truth.json").read_text(encoding="utf-8"))
    g_run = json.loads((ROOT / "runs/ghateyab.json").read_text(encoding="utf-8"))
    st = s["stock"]
    pol = st["policies"]
    sd = json.loads(SANADSANJ.read_text(encoding="utf-8"))["runs"]["sanadsanj"]
    r = s["runs"]
    g, f, e, liar = r["ghateyab"], r["fuzzy_text"], r["exact_text"], r["ghateyab_liar"]
    assert sum(v for _, v in FUNDS) == 1000
    funds = "".join(
        f'<tr><td>{name}</td><td class="n">{fa_digits(v // 10)}٪</td><td class="n">{fa_digits(v)}</td>'
        f'<td><div class="bar" style="width:{v / 550 * 100:.0f}%"></div></td></tr>' for name, v in FUNDS)
    results = "".join(
        f'<tr class="{"hl" if k == "ghateyab" else ""}"><td>{LABELS[k]}</td>'
        f'<td class="n">{fa_digits(r[k]["requests"]["right"])} از {fa_digits(s["requests"])}</td>'
        f'<td class="n {"bad" if r[k]["requests"]["wrong"] else ""}">{fa_digits(r[k]["requests"]["wrong"])}</td>'
        f'<td class="n">{fa_digits(r[k]["pairs_found"])} از {fa_digits(r[k]["pairs_true_identifiable"])}</td>'
        f'<td class="n {"bad" if r[k]["pairs_wrong"] else ""}">{fa_digits(r[k]["pairs_wrong"])}</td></tr>' for k in LABELS)
    s_bad = sd["decisions"]["wrong"] + sd["decisions"]["unsupported"]
    y = fin["years"]
    m = lambda v: ("−" if v < 0 else "") + fa_digits(f"{abs(v) / 1e6:,.0f}").replace(",", "٬")  # noqa: E731
    fmt = {"sites": fa_digits}
    finance = "".join(
        f'<tr{" class=hl" if k == "cash" else ""}><td>{label}</td>' +
        "".join(f'<td class="n">{fmt.get(k, m)(v)}</td>' for v in y[k]) + "</tr>"
        for k, label in (("sites", "سایت فعال"), ("revenue", "درآمد"), ("cost", "هزینه"),
                         ("profit", "سود یا زیان"), ("cash", "ماندهٔ نقد")))
    r12 = st["curve"]["rule"][-1]
    rp, sp, pp, fp = pol["rule"], pol["site"], pol["pooled_ghateyab"], pol["pooled_fuzzy_text"]
    fill = {
        "font": base64.b64encode((ROOT / "web/fonts/Vazirmatn.woff2").read_bytes()).decode(),
        "email": "farahanirashin@gmail.com",
        "model": s["model"],
        "items": fa_digits(s["items"]),
        "calls": fa_digits(g["model_calls"]),
        "minutes": fa_digits(max(1, round(g["model_ms"] / 60000))),
        "g_found": fa_digits(g["pairs_found"]),
        "g_total": fa_digits(g["pairs_true_identifiable"]),
        "g_wrong": count(g["pairs_wrong"]),
        "e_found": count(e["pairs_found"]),
        "f_wrong": fa_digits(f["pairs_wrong"]),
        "f_found": count(f["pairs_found"]),
        "f_danger": fa_digits(f["dangerous_suggestions"]),
        "g_buy": toman(g["safe_buy_value"]),
        "ceiling_buy": toman(s["ceiling_buy_value"]),
        "liar_wrong": count(liar["pairs_wrong"] + liar["requests"]["wrong"]),
        "r_right": fa_digits(g["requests"]["right"]),
        "r_total": fa_digits(s["requests"]),
        "r_value": toman(g["requests"]["right_value"]),
        "f_r_wrong": fa_digits(f["requests"]["wrong"]),
        "f_r_wrong_value": toman(f["requests"]["wrong_value"]),
        "g_wrong_phrase": "بدون ادغام اشتباه" if g["pairs_wrong"] == 0 else f"با {fa_digits(g['pairs_wrong'])} ادغام اشتباه",
        "ratio": fa_digits(f"{g['safe_buy_value'] / (5 * SITE_PRICE):.1f}").replace(".", "٫"),
        "demo_url": DEMO_URL,
        "stock_chart": stock_chart(st["curve"]),
        "p_fill": pct(pp["fill_pct"]), "p_cap": toman(pp["avg_stock_value"]),
        "r_fill": pct(rp["fill_pct"]), "r_cap": toman(rp["avg_stock_value"]),
        "r12_fill": pct(r12["fill_pct"]), "r12_cap": toman(r12["avg_stock_value"]),
        "s_fill": pct(sp["fill_pct"]),
        "freed": toman(sp["avg_stock_value"] - pp["avg_stock_value"]),
        "freed_big": big(sp["avg_stock_value"] - pp["avg_stock_value"]),
        "r_value_big": big(g["requests"]["right_value"]),
        "liar_seeds": fa_digits(s["liar_seeds"]["seeds"]),
        "fz_wrong": count(fp["wrong_transfers"]), "p_wrong": count(pp["wrong_transfers"]),
        "service": pct(st["service"] * 100),
        "classes": "نوع مصرف قلم‌ها: " + "، ".join(f"{CLASS_FA[k]} {fa_digits(v)}" for k, v in
                                                sorted(st["classes"].items(), key=lambda kv: -kv[1])),
        "sites3": fa_digits(y["sites"][2]), "rev3": toman(y["revenue"][2]),
        "finance": finance,
        "model_errors": model_errors(g_run, truth, truth["parts"]),
        "s_pct": fa_digits(f"{sd['auto_correct_pct']:g}").replace(".", "٫"),
        "s_bad": count(s_bad),
        "funds": funds,
        "results": results,
    }
    page = (ROOT / "deck/template.html").read_text(encoding="utf-8")
    for k, v in fill.items():
        page = page.replace("{{" + k + "}}", str(v))
    assert "{{" not in page, page[page.index("{{"):page.index("{{") + 40]
    html = ROOT / "deck/deck.html"
    html.write_text(page, encoding="utf-8")
    pdf = ROOT / "deck/ghateyab_deck.pdf"
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={pdf}", html.as_uri()], check=True, capture_output=True)
    print(pdf, pdf.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
