"""Five factories' spare-part lists, stock, monthly consumption and open purchase requests, with the truth.

Everything is invented: the factories, item codes, quantities and prices. Part numbers follow
the manufacturers' published formats so the hard cases look like real ones, but prices are
illustrative only. Each item records which real part it is (the truth) and whether its own
description carries enough to identify it. The engine never sees the truth.

Factories A, B and C carry a hand-written core of hard cases. A seeded catalogue of part
families adds near-identical siblings spread over all five factories, written in the styles the
core uses. Every item gets 36 months of consumption history. The next 24 months are drawn from
the same process and kept in the truth, so a stock policy set today can be scored on what
happens next.
"""
import math
import random

from .text import fa_digits

FACTORIES = {
    "A": "کارخانهٔ الف · شوینده",
    "B": "کارخانهٔ ب · سلولزی",
    "C": "کارخانهٔ ج · پلاستیک",
    "D": "کارخانهٔ د · غذایی",
    "E": "کارخانهٔ ه · آرایشی و بهداشتی",
}
HISTORY_MONTHS = 36
FUTURE_MONTHS = 24

CATEGORIES = {
    "bearing": "بلبرینگ", "contactor": "کنتاکتور", "plc": "پی‌ال‌سی", "inverter": "اینورتر",
    "pneumatic_cylinder": "جک پنوماتیک", "sensor": "سنسور", "mechanical_seal": "مکانیکال سیل",
    "filter": "فیلتر", "belt": "تسمه", "chain": "زنجیر", "other": "سایر",
}

# Brand names as factories write them. Code checks a brand against these, never against the model.
BRANDS = {
    "SKF": ["SKF", "اس کا اف", "اسکاف", "اس‌کی‌اف"],
    "FAG": ["FAG", "فاگ"],
    "NSK": ["NSK", "ان اس کا"],
    "Siemens": ["SIEMENS", "زیمنس"],
    "Schneider": ["SCHNEIDER", "اشنایدر", "شنایدر"],
    "Festo": ["FESTO", "فستو"],
    "Omron": ["OMRON", "امرن", "اومرون"],
    "Sick": ["SICK", "سیک"],
    "Burgmann": ["BURGMANN", "بورگمن"],
    "Hydac": ["HYDAC", "هایداک"],
    "Optibelt": ["OPTIBELT", "اپتی بلت"],
    "Renold": ["RENOLD", "رنولد"],
    "Danfoss": ["DANFOSS", "دانفوس"],
}

# (id, category, brand, part number, price in toman, lead time in months)
PARTS = [
    ("b6205rs", "bearing", "SKF", "6205-2RS", 1_450_000, 3),
    ("b6205z", "bearing", "SKF", "6205-2Z", 1_380_000, 3),
    ("b6205rsc3", "bearing", "SKF", "6205-2RS C3", 1_620_000, 3),
    ("b6206rs", "bearing", "SKF", "6206-2RS", 1_890_000, 3),
    ("b6308zc3", "bearing", "SKF", "6308-2Z C3", 4_350_000, 3),
    ("b22220e", "bearing", "SKF", "22220 E", 38_500_000, 5),
    ("bfag6205", "bearing", "FAG", "6205-2RSR", 1_390_000, 3),
    ("bnsk6205", "bearing", "NSK", "6205DDU", 1_250_000, 3),
    ("c26ap", "contactor", "Siemens", "3RT2026-1AP00", 9_800_000, 4),
    ("c26bb", "contactor", "Siemens", "3RT2026-1BB40", 11_200_000, 4),
    ("cd25m7", "contactor", "Schneider", "LC1D25M7", 7_900_000, 3),
    ("cd25bd", "contactor", "Schneider", "LC1D25BD", 9_100_000, 3),
    ("plcdc", "plc", "Siemens", "6ES7214-1AG40-0XB0", 95_000_000, 6),
    ("plcac", "plc", "Siemens", "6ES7214-1BG40-0XB0", 92_000_000, 6),
    ("inv75", "inverter", "Danfoss", "FC-302P7K5T5E20H1", 182_000_000, 6),
    ("inv55", "inverter", "Danfoss", "FC-302P5K5T5E20H1", 148_000_000, 6),
    ("cyl100", "pneumatic_cylinder", "Festo", "DSBC-50-100-PPVA-N3", 38_000_000, 4),
    ("cyl125", "pneumatic_cylinder", "Festo", "DSBC-50-125-PPVA-N3", 41_000_000, 4),
    ("prox1", "sensor", "Omron", "E2E-X5ME1", 4_200_000, 3),
    ("prox2", "sensor", "Omron", "E2E-X5ME2", 4_200_000, 3),
    ("photo", "sensor", "Sick", "WL12-3P2431", 14_500_000, 4),
    ("seal35", "mechanical_seal", "Burgmann", "MG1/35-G60", 42_000_000, 5),
    ("seal38", "mechanical_seal", "Burgmann", "MG1/38-G60", 44_500_000, 5),
    ("filt10", "filter", "Hydac", "0160 D 010 BN4HC", 12_300_000, 4),
    ("filt20", "filter", "Hydac", "0160 D 020 BN4HC", 11_800_000, 4),
    ("spa1250", "belt", "Optibelt", "SPA 1250", 1_900_000, 2),
    ("spb1250", "belt", "Optibelt", "SPB 1250", 2_600_000, 2),
    ("ch16b1", "chain", "Renold", "16B-1", 6_500_000, 3),
    ("ch16b2", "chain", "Renold", "16B-2", 12_400_000, 3),
]

# What each factory holds: (factory, part, description, stock, used in last 12 months, open request).
# Descriptions are written the way storekeepers write them. Items marked spec_only carry no
# part number, or no brand, so nothing in them can identify a part.
ITEMS = [
    ("A", "b6205rs", "بلبرینگ SKF 6205-2RS", 18, 30, 40),
    ("B", "b6205rs", "بلبرینگ ۶۲۰۵ دوطرف لاستیک اس کا اف - موتور پمپ ۳", 6, 20, 0),
    ("B", "b6205rs", "BRG SKF 62052RS", 4, 0, 0),
    ("C", "b6205rs", "بلبرینگ ۶۲۰۵ دوطرف لاستیک", 10, 12, 0, "spec_only"),
    ("C", "b6205z", "بلبرینگ 6205-2Z SKF نوار نقاله", 60, 8, 0),
    ("A", "b6205rsc3", "بلبرینگ 6205-2RS C3 اسکاف - الکتروموتور میکسر", 8, 6, 0),
    ("B", "b6206rs", "بلبرینگ SKF 6206-2RS", 12, 10, 0),
    ("A", "b6308zc3", "یاتاقان ۶۳۰۸ دوطرف فلزی لقی C3 اس‌کی‌اف", 5, 4, 0),
    ("C", "b6308zc3", "BEARING 6308-2Z/C3 SKF", 2, 2, 4),
    ("A", "b22220e", "رولبرینگ ۲۲۲۲۰ E اس کا اف - گیربکس اکسترودر", 0, 2, 2),
    ("B", "b22220e", "رولبرینگ بشکه‌ای SKF 22220E", 6, 2, 0),
    ("C", "bfag6205", "بلبرینگ FAG 6205-2RSR", 25, 10, 0),
    ("B", "bnsk6205", "بلبرینگ NSK 6205DDU", 30, 6, 0),
    ("A", "c26ap", "کنتاکتور زیمنس 3RT2026-1AP00 بوبین ۲۲۰ ولت", 12, 6, 0),
    ("C", "c26ap", "کنتاکتور SIEMENS ۳RT۲۰۲۶-۱AP۰۰", 1, 4, 5),
    ("B", "c26bb", "کنتاکتور زیمنس 3RT2026-1BB40 بوبین 24VDC", 20, 2, 0),
    ("C", "c26ap", "کنتاکتور ۲۵ آمپر زیمنس بوبین ۲۲۰ ولت", 3, 0, 0, "spec_only"),
    ("A", "cd25m7", "کنتاکتور اشنایدر LC1D25M7", 9, 5, 0),
    ("C", "cd25bd", "کنتاکتور شنایدر LC1-D25BD تابلو ۴", 7, 1, 0),
    ("B", "plcdc", "پی ال سی زیمنس CPU 1214C 6ES7 214-1AG40-0XB0", 3, 0, 0),
    ("C", "plcdc", "سی پی یو زیمنس 6ES7214-1AG40-0XB0", 0, 1, 1),
    ("A", "plcac", "PLC SIEMENS 6ES7214-1BG40-0XB0 خط بسته‌بندی", 2, 0, 0),
    ("A", "inv75", "اینورتر دانفوس FC-302P7K5T5E20H1 هوا ساز", 2, 1, 0),
    ("B", "inv75", "درایو DANFOSS FC302 P7K5 T5 E20 H1", 0, 1, 1),
    ("C", "inv75", "اینورتر دانفوس ۷.۵ کیلووات FC302", 1, 0, 0, "spec_only"),
    ("C", "inv55", "اینورتر دانفوس FC-302P5K5T5E20H1", 1, 0, 0),
    ("A", "cyl100", "جک پنوماتیک فستو DSBC-50-100-PPVA-N3", 0, 3, 2),
    ("B", "cyl100", "سیلندر FESTO DSBC 50-100 PPVA N3 پرس", 3, 0, 0),
    ("C", "cyl125", "جک فستو DSBC-50-125-PPVA-N3", 4, 1, 0),
    ("C", "cyl100", "جک فستو قطر ۵۰ کورس ۱۰۰", 2, 0, 0, "spec_only"),
    ("A", "prox1", "سنسور القایی امرن E2E-X5ME1", 3, 8, 10),
    ("B", "prox1", "سنسور OMRON E2E-X5ME1 M18", 15, 6, 0),
    ("C", "prox1", "سنسور اومرون E2E X5ME1", 4, 4, 0),
    ("B", "prox2", "سنسور القایی امرن E2E-X5ME2 (NC)", 10, 2, 0),
    ("C", "photo", "چشمی SICK WL12-3P2431", 5, 2, 0),
    ("A", "seal35", "مکانیکال سیل بورگمن MG1/35-G60 پمپ سانتریفیوژ", 0, 2, 2),
    ("C", "seal35", "آب‌بند مکانیکی BURGMANN MG1 35 G60", 4, 2, 0),
    ("B", "seal38", "مکانیکال سیل بورگمن MG1/38-G60", 6, 1, 0),
    ("C", "seal35", "مکانیکال سیل بورگمن شفت ۳۵", 1, 0, 0, "spec_only"),
    ("A", "filt20", "المنت فیلتر هیدرولیک هایداک 0160D020BN4HC", 8, 6, 0),
    ("B", "filt10", "المنت فیلتر HYDAC 0160 D 010 BN4HC", 10, 12, 0),
    ("C", "filt10", "فیلتر هایداک ۰۱۶۰ D ۰۱۰ BN۴HC", 0, 6, 6),
    ("A", "spa1250", "تسمه اپتی بلت SPA 1250", 40, 24, 0),
    ("B", "spa1250", "تسمه SPA1250 OPTIBELT", 10, 12, 0),
    ("C", "spa1250", "تسمه اپتی بلت SPA-1250 کمپرسور", 2, 10, 20),
    ("B", "spb1250", "تسمه اپتی بلت SPB 1250", 12, 6, 0),
    ("A", "ch16b1", "زنجیر رنولد 16B-1 نوار نقاله", 6, 4, 0),
    ("C", "ch16b1", "زنجیر RENOLD 16B1", 0, 3, 3),
    ("B", "ch16b2", "زنجیر رنولد 16B-2 دوردیفه", 8, 2, 0),
]

# This week's purchase requests, typed by maintenance engineers: (factory, text, qty, true part).
# The true part is None when the group holds no such part. spec_only marks a request whose text
# names no part number, so it cannot be identified from the text.
REQUESTS = [
    ("A", "۲ عدد سنسور القایی امرن E2E-X5ME2 نوع NC برای خط ۲", 2, "prox2"),
    ("A", "اینورتر دانفوس FC-302P5K5T5E20H1 جایگزین درایو سوخته میکسر", 1, "inv55"),
    ("B", "پی ال سی زیمنس 6ES7214-1BG40-0XB0 برای خط جدید", 2, "plcac"),
    ("A", "بلبرینگ ۶۲۰۵ دوطرف فلزی SKF نوار نقاله", 10, "b6205z"),
    ("C", "کنتاکتور زیمنس ۲۵ آمپر بوبین ۲۴ ولت DC", 5, "c26bb", "spec_only"),
    ("C", "تسمه SPB 1250 اپتی بلت کمپرسور", 6, "spb1250"),
    ("A", "جک فستو DSBC-50-125-PPVA-N3 پرس", 1, "cyl125"),
    ("B", "بلبرینگ NSK 6206DDU موتور پمپ", 4, None),
    ("C", "مکانیکال سیل بورگمن MG1/38-G60 پمپ آب", 2, "seal38"),
]

# Single-factory parts that overlap nothing: ordinary catalogue noise, some close to the parts above.
_FILLER = [
    ("bearing", "SKF", ["6004-2RS", "6007-2Z", "6203-2RS", "6304-2Z", "6310-2RS C3", "NU 312 ECP", "22216 E", "6209-2Z"]),
    ("contactor", "Siemens", ["3RT2015-1AP01", "3RT2017-1BB41", "3RT2035-1AP00", "3RT2038-1AP00"]),
    ("contactor", "Schneider", ["LC1D09M7", "LC1D18M7", "LC1D32BD", "LC1D40AM7"]),
    ("sensor", "Omron", ["E2E-X8MD1", "E3Z-D61", "E2E-X2D1-N"]),
    ("sensor", "Sick", ["WT12-2P430", "IME18-08BPSZC0S"]),
    ("belt", "Optibelt", ["SPZ 1000", "SPA 1400", "SPB 1600", "XPZ 875"]),
    ("filter", "Hydac", ["0240 D 010 BN4HC", "0110 D 005 BN4HC"]),
    ("pneumatic_cylinder", "Festo", ["DSBC-32-50-PPVA-N3", "DSBC-63-200-PPVA-N3", "ADN-25-40-A-P-A"]),
    ("chain", "Renold", ["12B-1", "20B-1", "08B-2"]),
]
_FILLER_PRICE = {"bearing": (900_000, 9_000_000), "contactor": (3_000_000, 20_000_000),
                 "sensor": (2_500_000, 18_000_000), "belt": (900_000, 4_000_000),
                 "filter": (6_000_000, 20_000_000), "pneumatic_cylinder": (15_000_000, 60_000_000),
                 "chain": (3_000_000, 15_000_000)}
_FA_WORD = {"bearing": ["بلبرینگ", "رولبرینگ"], "contactor": ["کنتاکتور"], "sensor": ["سنسور", "چشمی"],
            "belt": ["تسمه"], "filter": ["المنت فیلتر"], "pneumatic_cylinder": ["جک پنوماتیک", "سیلندر"],
            "chain": ["زنجیر"]}
_PLACES = ["", "", " - خط ۲", " - کمپرسور", " - میکسر", " - نوار نقاله", " تابلو ۳", " - پمپ ۱"]


# Part families for the seeded catalogue: (category, brand, part numbers, price range, lead months).
# Siblings differ by one size, coil voltage or suffix, which is where a wrong merge costs a line stop.
_B = ["6201", "6202", "6204", "6207", "6208", "6305", "6306", "6309", "6311", "6312"]
FAMILIES = [
    ("bearing", "SKF", [f"{b}-{s}" for b in _B for s in ("2RS", "2Z")] + [f"{b}-2RS C3" for b in _B[3:7]],
     (900_000, 7_500_000), (2, 3)),
    ("bearing", "FAG", [f"{b}-{s}" for b in _B[:6] for s in ("2RSR", "2ZR")], (800_000, 6_500_000), (2, 3)),
    ("bearing", "NSK", [f"{b}{s}" for b in _B[:6] for s in ("DDU", "ZZ")], (750_000, 6_000_000), (2, 3)),
    ("contactor", "Siemens", [f"3RT20{n}-1{c}" for n in ("16", "18", "24", "25", "27", "28", "36", "37")
                              for c in ("AP00", "BB40")], (3_500_000, 18_000_000), (3, 4)),
    ("contactor", "Schneider", [f"LC1D{n}{c}" for n in ("12", "32", "38", "50A", "65A") for c in ("M7", "BD")],
     (3_000_000, 22_000_000), (2, 3)),
    ("other", "Siemens", [f"3RV2011-1{c}10" for c in ("CA", "DA", "EA", "FA", "GA", "HA")], (4_000_000, 9_000_000), (3, 4)),
    ("plc", "Siemens", ["6ES7212-1AE40-0XB0", "6ES7215-1AG40-0XB0", "6ES7221-1BF32-0XB0", "6ES7222-1BF32-0XB0",
                        "6ES7223-1PL32-0XB0", "6ES7231-4HD32-0XB0"], (18_000_000, 110_000_000), (5, 6)),
    ("inverter", "Danfoss", [f"FC-302P{k}T5E20H1" for k in ("1K5", "2K2", "3K0", "4K0", "11K", "15K")] +
     [f"FC-051P{k}T4E20H3" for k in ("1K5", "2K2", "4K0")], (45_000_000, 260_000_000), (5, 6)),
    ("pneumatic_cylinder", "Festo", [f"DSBC-{d}-{s}-PPVA-N3" for d in ("32", "40", "63") for s in ("50", "100", "160")] +
     [f"ADN-{d}-{s}-A-P-A" for d in ("20", "32") for s in ("25", "50")], (14_000_000, 65_000_000), (3, 4)),
    ("sensor", "Omron", [f"E2E-X{n}{t}" for n in ("2", "8", "10") for t in ("ME1", "ME2")] + ["E3Z-T61", "E3Z-R61"],
     (2_500_000, 9_000_000), (2, 3)),
    ("sensor", "Sick", ["WL4S-3P2230", "WTB4S-3P2161", "IME12-04BPSZC0K", "IME18-08BPSZC0K", "WT12-2P430"],
     (5_000_000, 19_000_000), (3, 4)),
    ("mechanical_seal", "Burgmann", [f"MG1/{d}-G60" for d in ("25", "28", "30", "32", "40", "45")] +
     [f"M7N/{d}-G9" for d in ("35", "45")], (28_000_000, 62_000_000), (4, 5)),
    ("filter", "Hydac", [f"{b} D {m} BN4HC" for b in ("0110", "0240", "0330") for m in ("010", "020")],
     (6_000_000, 22_000_000), (3, 4)),
    ("belt", "Optibelt", [f"{t} {n}" for t in ("SPZ", "SPA", "SPB", "XPA") for n in ("1060", "1400", "1800")],
     (900_000, 4_500_000), (1, 2)),
    ("chain", "Renold", ["08B-1", "10B-1", "10B-2", "12B-2", "16B-3", "20B-2"], (2_500_000, 24_000_000), (2, 3)),
]
_LATIN_WORD = {"bearing": ["BRG", "BEARING"], "contactor": ["CONTACTOR"], "sensor": ["SENSOR"],
               "belt": ["V-BELT"], "filter": ["FILTER ELEMENT"], "pneumatic_cylinder": ["CYLINDER"],
               "chain": ["CHAIN"], "plc": ["PLC"], "inverter": ["DRIVE"], "mechanical_seal": ["MECH SEAL"],
               "other": ["MPCB"]}
_FA_WORD.update({"plc": ["پی ال سی", "ماژول زیمنس"], "inverter": ["اینورتر", "درایو"],
                 "mechanical_seal": ["مکانیکال سیل", "آب‌بند مکانیکی"], "other": ["کلید حرارتی", "بریکر موتوری"]})
_PLACES += [" - خط پرکن", " - دیگ بخار", " - چیلر", " - تونل پخت", " - بسته‌بندی ۲", " - تصفیه‌خانه"]
# How many factories a catalogue part appears in.
_SPREAD = [(1, 0.40), (2, 0.30), (3, 0.17), (4, 0.09), (5, 0.04)]
SPEC_ONLY_SHARE = 0.08
DUPLICATE_SHARE = 0.03


def _pick(rng, weighted):
    x, acc = rng.random(), 0.0
    for v, w in weighted:
        acc += w
        if x < acc:
            return v
    return weighted[-1][0]


def _key(pn: str) -> str:
    return "".join(ch for ch in pn.upper() if ch.isalnum())


def _write(rng, cat: str, brand: str, pn: str) -> str:
    """One storekeeper's line for a part: word, brand alias and number in some order and spelling."""
    if brand == "SKF" and cat == "bearing" and rng.random() < 0.35:
        num = pn.split("-")[0]
        phrase = {"2RS": "دوطرف لاستیک", "2Z": "دوطرف فلزی"}[pn.split("-")[1].split()[0]]
        written = f"{fa_digits(num)} {phrase}" + (" لقی C3" if "C3" in pn else "")
    else:
        style = rng.random()
        if style < 0.45:
            written = pn
        elif style < 0.6:
            written = pn.replace("-", "")
        elif style < 0.75:
            written = pn.replace("-", " ")
        else:
            written = fa_digits(pn)
    word = rng.choice(_FA_WORD[cat] if rng.random() < 0.8 else _LATIN_WORD[cat])
    alias = rng.choice(BRANDS[brand])
    line = rng.choice([f"{word} {alias} {written}", f"{word} {written} {alias}", f"{alias} {written} {word}"])
    return line + rng.choice(_PLACES)


def _write_spec_only(rng, cat: str, brand: str, pn: str) -> str:
    """A line that names the kind of part but not enough to identify it: no brand, or no number."""
    word = rng.choice(_FA_WORD[cat])
    if rng.random() < 0.5:
        return f"{word} {fa_digits(pn.split('-')[0].split()[0])}" + rng.choice(_PLACES)
    return f"{word} {rng.choice(BRANDS[brand])}" + rng.choice([" سایز مشابه قبلی", " طبق نمونه", " - خط ۲", ""])


# Demand classes after Syntetos and Boylan: chance of any use in a month, and how lumpy a use is.
_CLASSES = [("smooth", 0.15, (0.8, 1.0), 0.3), ("erratic", 0.10, (0.7, 1.0), 1.2),
            ("intermittent", 0.45, (0.12, 0.5), 0.3), ("lumpy", 0.30, (0.08, 0.4), 1.2)]


def _process(rng, price: int, target_12m: int | None):
    """Monthly demand process for one item: occurrence probability, mean size per use, lumpiness."""
    pick = _pick(rng, [(c[0], c[1]) for c in _CLASSES])
    name, _, (lo, hi), cv = next(c for c in _CLASSES if c[0] == pick)
    p = rng.uniform(lo, hi)
    if target_12m is not None:
        mean_size = max(1.0, target_12m / max(1.0, 12 * p))
    else:
        scale = 1.0 if price < 10_000_000 else 0.5 if price < 50_000_000 else 0.25
        mean_size = max(1.0, rng.choice([1, 1, 1, 2, 2, 3, 4]) * scale)
    return {"class": name, "p": p, "size": mean_size, "cv": cv}


def _draw(rng, proc, months: int, rate: float = 1.0) -> list[int]:
    out = []
    for _ in range(months):
        if rng.random() < min(1.0, proc["p"] * rate):
            m = proc["size"]
            # Gamma-sized uses, rounded up, so a use is never zero units.
            k = 1 / (proc["cv"] ** 2)
            out.append(max(1, math.ceil(rng.gammavariate(k, m / k) - 0.5)))
        else:
            out.append(0)
    return out


def _fix_last_year(rng, hist: list[int], used: int) -> list[int]:
    """Make the last 12 months add up to the hand-written yearly use, keeping the months it fell in."""
    last = hist[-12:]
    if used == 0:
        return hist[:-12] + [0] * 12
    months = [i for i, v in enumerate(last) if v] or [rng.randrange(12)]
    months = months[:used]
    new = [0] * 12
    for i in months:
        new[i] = 1
    for _ in range(used - len(months)):
        new[rng.choice(months)] += 1
    return hist[:-12] + new


def build(seed: int = 1405) -> dict:
    rng = random.Random(seed)
    parts = {p[0]: {"id": p[0], "category": p[1], "brand": p[2], "part_number": p[3],
                    "price": p[4], "lead_months": p[5]} for p in PARTS}
    rows = []
    for f, part, desc, stock, used, req, *flag in ITEMS:
        rows.append({"factory": f, "part": part, "desc": desc, "stock": stock, "used_12m": used,
                     "open_request": req, "spec_only": bool(flag)})
    for cat, brand, numbers in _FILLER:
        for pn in numbers:
            pid = "x_" + pn.replace(" ", "").replace("-", "").lower()
            lo, hi = _FILLER_PRICE[cat]
            parts[pid] = {"id": pid, "category": cat, "brand": brand, "part_number": pn,
                          "price": rng.randrange(lo // 10_000, hi // 10_000) * 10_000,
                          "lead_months": rng.choice([2, 3, 4])}
            alias = rng.choice(BRANDS[brand])
            word = rng.choice(_FA_WORD[cat])
            written = pn if rng.random() < 0.7 else fa_digits(pn)
            desc = rng.choice([f"{word} {alias} {written}", f"{word} {written} {alias}"]) + rng.choice(_PLACES)
            rows.append({"factory": rng.choice("ABCDE"), "part": pid, "desc": desc,
                         "stock": None, "used_12m": None, "open_request": 0, "spec_only": False})

    # The seeded catalogue. A part already in the core or the filler is never added twice.
    known = {(p["brand"], _key(p["part_number"])) for p in parts.values()}
    for cat, brand, numbers, (lo, hi), (l1, l2) in FAMILIES:
        for pn in numbers:
            if (brand, _key(pn)) in known:
                continue
            known.add((brand, _key(pn)))
            pid = "g_" + _key(brand + pn).lower()
            parts[pid] = {"id": pid, "category": cat, "brand": brand, "part_number": pn,
                          "price": rng.randrange(lo // 10_000, hi // 10_000) * 10_000,
                          "lead_months": rng.randint(l1, l2)}
            sites = rng.sample("ABCDE", _pick(rng, _SPREAD))
            if rng.random() < DUPLICATE_SHARE:
                sites.append(sites[0])
            for f in sites:
                spec = rng.random() < SPEC_ONLY_SHARE
                desc = _write_spec_only(rng, cat, brand, pn) if spec else _write(rng, cat, brand, pn)
                rows.append({"factory": f, "part": pid, "desc": desc, "stock": None, "used_12m": None,
                             "open_request": 0, "spec_only": spec})

    # Consumption: 36 months on the books, 24 more that only the truth holds. One item in ten
    # changes regime a year ago, a new line or a retired one, and keeps the new rate.
    for r in rows:
        price = parts[r["part"]]["price"]
        proc = _process(rng, price, r["used_12m"])
        rate = rng.choice([0.4, 1.8]) if rng.random() < 0.1 else 1.0
        hist = _draw(rng, proc, HISTORY_MONTHS - 12) + _draw(rng, proc, 12, rate)
        if r["used_12m"] is not None:
            hist = _fix_last_year(rng, hist, r["used_12m"])
        r["history"], r["class"], r["future"] = hist, proc["class"], _draw(rng, proc, FUTURE_MONTHS, rate)
        r["used_12m"] = sum(hist[-12:])
        if r["stock"] is None:
            lead = parts[r["part"]]["lead_months"]
            need = r["used_12m"] / 12 * (lead + 1)
            r["stock"] = max(0, round(need * rng.choice([0, 0.3, 0.8, 1.2, 2, 3.5])) + rng.choice([0, 0, 1, 2]))
            if r["stock"] < need * 0.5 and r["used_12m"] and rng.random() < 0.35:
                r["open_request"] = max(1, round(need))

    # Each factory numbers its own items its own way.
    rng.shuffle(rows)
    counters = {"A": 10_200, "B": 4_400, "C": 70_010, "D": 300, "E": 52_000}
    prefix = {"A": "A-", "B": "MB", "C": "PL/", "D": "D", "E": "E-"}
    items, truth = [], {}
    for r in sorted(rows, key=lambda r: r["factory"]):
        counters[r["factory"]] += rng.randrange(3, 40)
        n = counters[r["factory"]]
        iid = f"{prefix[r['factory']]}{n:05d}" if r["factory"] == "D" else f"{prefix[r['factory']]}{n}"
        items.append({"id": iid, "factory": r["factory"], "desc": r["desc"], "stock": r["stock"],
                      "used_12m": r["used_12m"], "history": r["history"], "open_request": r["open_request"],
                      "price": parts[r["part"]]["price"], "lead_months": parts[r["part"]]["lead_months"]})
        truth[iid] = {"part": r["part"], "identifiable": not r["spec_only"], "class": r["class"],
                      "future": r["future"]}
    requests, request_truth = [], {}
    for n, (f, text, qty, part, *flag) in enumerate(REQUESTS + _requests(rng, parts, rows), 1):
        rid = f"PR-{n:03d}"
        requests.append({"id": rid, "factory": f, "text": text, "qty": qty})
        request_truth[rid] = {"part": part, "identifiable": not flag}
    return {"factories": FACTORIES, "categories": CATEGORIES, "brands": BRANDS,
            "items": items, "requests": requests, "truth": truth, "request_truth": request_truth,
            "parts": parts}


def _requests(rng, parts: dict, rows: list[dict]) -> list[tuple]:
    """Purchase requests for factories D and E, typed the way engineers type them."""
    held = {}
    for r in rows:
        if parts[r["part"]]["id"].startswith("g_"):
            held.setdefault(r["part"], set()).add(r["factory"])
    common = sorted(p for p, fs in held.items() if len(fs) >= 2)
    out = []
    for pid in rng.sample(common, 10):
        p = parts[pid]
        f = rng.choice([x for x in "DE" if x not in held[pid]] or list("DE"))
        qty = rng.choice([1, 2, 2, 4, 6])
        word = rng.choice(_FA_WORD[p["category"]])
        alias = rng.choice(BRANDS[p["brand"]])
        place = rng.choice(["خط پرکن", "دیگ بخار", "چیلر", "تونل پخت", "بسته‌بندی ۲"])
        if rng.random() < 0.2:
            out.append((f, f"{fa_digits(qty)} عدد {word} {alias} مشابه نمونهٔ {place}", qty, pid, "spec_only"))
        else:
            out.append((f, f"{fa_digits(qty)} عدد {word} {alias} {p['part_number']} برای {place}", qty, pid))
    # Two requests for parts nobody in the group holds, one a sibling of a held part.
    out.append(("D", "مکانیکال سیل بورگمن MG1/50-G60 پمپ شربت", 2, None))
    out.append(("E", "کنتاکتور اشنایدر LC1D80M7 کمپرسور هوا", 1, None))
    return out
