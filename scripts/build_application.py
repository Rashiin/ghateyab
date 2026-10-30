"""Write the answers for the REASON application form to APPLICATION_FA.md, numbers from the runs."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghateyab.text import fa_digits  # noqa: E402
from scripts.build_deck import DEMO_URL, SANADSANJ, toman  # noqa: E402


def main():
    s = json.loads((ROOT / "runs/summary.json").read_text(encoding="utf-8"))
    sd = json.loads(SANADSANJ.read_text(encoding="utf-8"))["runs"]["sanadsanj"]
    g, f, liar = s["runs"]["ghateyab"], s["runs"]["fuzzy_text"], s["runs"]["ghateyab_liar"]
    none = lambda n: "هیچ" if n == 0 else fa_digits(n)  # noqa: E731
    s_pct = fa_digits(f"{sd['auto_correct_pct']:g}").replace(".", "٫")
    without = lambda n, what: f"بدون هیچ {what}" if n == 0 else f"با {fa_digits(n)} {what}"  # noqa: E731
    s_bad = without(sd["decisions"]["wrong"] + sd["decisions"]["unsupported"], "تطبیق بی‌پشتوانه")

    st = s["stock"]["policies"]
    rp, sp, pp, fp = st["rule"], st["site"], st["pooled_ghateyab"], st["pooled_fuzzy_text"]
    pct = lambda x: fa_digits(f"{x:g}").replace(".", "٫") + "٪"  # noqa: E731
    problem = (
        "مسئله: کارخانه‌های گروه هرکدام قطعات یدکی‌شان را جدا و با شرح آزاد کدگذاری می‌کنند. یک قطعه در "
        "یک کارخانه «BRG SKF 62052RS» است و در دیگری «بلبرینگ ۶۲۰۵ دوطرف لاستیک اس کا اف». گروه نمی‌بیند "
        "قطعه‌ای که یک کارخانه با هزینه و تأخیر وارد می‌کند، در انبار کارخانهٔ دیگر مانده است. هر کارخانه هم "
        "جداگانه و با میانگین ساده ذخیره نگه می‌دارد، در حالی که مصرف قطعهٔ یدکی گاه‌به‌گاه است؛ نتیجه هم کمبود "
        "است و هم سرمایهٔ خوابیده. پاک‌سازی با شباهت متن قطعه‌های نزدیک ولی متفاوت را یکی می‌کند، و نصب قطعهٔ "
        "اشتباه یعنی توقف خط.\n\n"
        "راهکار: قطعه‌یاب. یک مدل زبانی باز روی سرور خود گروه شرح انباردار و متن درخواست خرید را می‌خواند و "
        "سازنده و شمارهٔ قطعه را پیشنهاد می‌دهد. کد خوانش را فقط وقتی می‌پذیرد که سازنده و شمارهٔ کامل، با همهٔ "
        "پسوندها، در خود متن آمده باشد. قلم‌های تأییدشده بین کارخانه‌ها یکی می‌شوند. پیش از هر خرید، انبار همهٔ "
        "کارخانه‌ها گشته می‌شود. نیاز هر قطعه در کل گروه با روش‌های پیش‌بینی مصرف گاه‌به‌گاه حساب می‌شود و گروه "
        "به‌جای ذخیرهٔ جدای هر کارخانه، موجودی مشترک نگه می‌دارد. هم‌ارزهای بین برندها و شرح‌های ناقص به مهندس "
        "نگهداری می‌رسد.\n\n"
        f"مرحله: نمونهٔ اولیهٔ کارکرده. روی پنج کارخانهٔ ساختگی با {fa_digits(s['items'])} قلم، قطعه‌یاب "
        f"{fa_digits(g['pairs_found'])} از {fa_digits(g['pairs_true_identifiable'])} جفت قطعهٔ مشترک را پیدا کرد، "
        f"{without(g['pairs_wrong'], 'ادغام اشتباه')}، و {fa_digits(g['requests']['right'])} از {fa_digits(s['requests'])} "
        f"درخواست خرید را درست پاسخ داد. روش رایج شباهت متن {fa_digits(f['pairs_wrong'])} ادغام اشتباه داشت. "
        f"در ۲۴ ماهی که هیچ سیاستی ندیده بود، موجودی مشترک قطعه‌یاب {pct(pp['fill_pct'])} نیاز را تأمین کرد، "
        f"در برابر {pct(rp['fill_pct'])} قاعدهٔ رایج، و {toman(sp['avg_stock_value'] - pp['avg_stock_value'])} "
        "سرمایهٔ کمتر از پیش‌بینی جداگانهٔ هر کارخانه لازم داشت. همین موجودی مشترک روی گروه‌های شباهت متن "
        f"{fa_digits(fp['wrong_transfers'])} بار قطعهٔ نادرست فرستاد. وقتی مدل را با برنامه‌ای عوض کردیم که عمداً "
        f"خطرناک‌ترین خوانش را می‌دهد، {none(liar['pairs_wrong'])} ادغام اشتباهی ثبت نشد."
    )
    team = (
        "درخواست فردی است. رشین فراهانی، بنیان‌گذار؛ دانشجوی دکتری مهندسی کامپیوتر. همین الگو، که مدل "
        "محلی پیشنهاد می‌دهد و کد با شاهد تصمیم می‌گیرد، را پیش‌تر در LedgerGuard برای دستیار مالی "
        "(github.com/Rashiin/ledgerguard) و در سندسنج برای مغایرت‌گیری بانکی ساخته‌ام؛ در سندسنج "
        f"{s_pct}٪ ردیف‌ها درست و خودکار بسته شد، {s_bad}. در ماه اول یک کارشناس ارشد نگهداری و "
        "تعمیرات پاره‌وقت و یک مهندس نرم‌افزار جذب می‌کنم."
    )
    md = f"""# پاسخ‌های فرم پذیرش REASON · قطعه‌یاب

فرم پنج گام دارد و هر گام جدا ذخیره می‌شود. همهٔ ارقام از `runs/summary.json` آمده است (مدل: {s['model']}). مهلت: ۳۰ آبان ۱۴۰۵.

## گام ۱: اطلاعات شخصی

* **نام و نام خانوادگی:** رشین فراهانی
* **ایمیل:** farahanirashin@gmail.com
* سال تولد، موبایل، شهر و لینکدین را خودتان وارد کنید.

## گام ۲: نحوهٔ مشارکت

* **درخواست به چه شکل است؟** فردی
* **نام تیم یا استارتاپ:** قطعه‌یاب
* **تعداد اعضای تیم:** ۱

## گام ۳: اطلاعات راهکار

**عنوان راهکار:** قطعه‌یاب: یکپارچه‌سازی و پیش‌بینی قطعات یدکی همهٔ کارخانه‌های گروه

**حوزهٔ مسئله:** زنجیره تأمین و انبارداری

**مسئله و راهکار خود را به‌اختصار توضیح دهید:**

{problem}

**لینک نمونهٔ اولیه، دمو یا مخزن کد:** https://{DEMO_URL}

اگر جای توضیح تیم بود:

{team}

## گام ۴: فایل‌ها

* **پیچ‌دک:** `deck/ghateyab_deck.pdf`، زیر ۱۰ مگابایت
* **پیش‌بینی مالی:** `deck/ghateyab_finance.xlsx`. همهٔ ارقام با فرمول از برگهٔ فرض‌ها حساب می‌شود.

## گام ۵: پذیرش و ارسال

قوانین محرمانگی و حریم خصوصی REASON را بخوانید، تیک بزنید و «ارسال درخواست» را بزنید.
"""
    out = ROOT / "APPLICATION_FA.md"
    out.write_text(md, encoding="utf-8")
    print(out, len(problem), "chars in the problem answer")


if __name__ == "__main__":
    main()
