"""Persian text normalisation, Jalali date arithmetic and number formatting."""
import re

_FA = "۰۱۲۳۴۵۶۷۸۹"
_AR = "٠١٢٣٤٥٦٧٨٩"
_TABLE = str.maketrans(
    {
        **{_FA[i]: str(i) for i in range(10)},
        **{_AR[i]: str(i) for i in range(10)},
        "ي": "ی",
        "ى": "ی",
        "ك": "ک",
        "ـ": None,  # tatweel
        "‌": " ",  # zero-width non-joiner
        "‎": None,
        "‏": None,
    }
)

# Words that name a kind of shop or a courtesy title. They never identify a party.
_STOP = {
    "فروشگاه", "شرکت", "سوپرمارکت", "سوپر", "هایپرمارکت", "هایپر", "مارکت", "مینی",
    "بقالی", "زنجیره", "ای", "اقای", "خانم", "و", "از", "به", "بابت", "برادران",
}


def norm(s: str) -> str:
    """Digits to ASCII, Arabic letter forms to Persian, ZWNJ to space, spaces collapsed."""
    s = s.translate(_TABLE)
    s = re.sub(r"[ً-ْ]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def tokens(s: str) -> list[str]:
    """Comparison tokens of a name: normalised, hamza and madda folded, shop words dropped."""
    s = norm(s).replace("ئ", "ی").replace("آ", "ا").replace("أ", "ا")
    return [t for t in re.split(r"[^\w]+", s) if t and t not in _STOP]


def fa_digits(x) -> str:
    return str(x).translate(str.maketrans("0123456789", _FA))


def rial(n: int) -> str:
    """Thousands-separated Persian digits, sign kept."""
    sign = "−" if n < 0 else ""
    return sign + fa_digits(f"{abs(n):,}").replace(",", "٬")


# Jalali dates as "YYYY/MM/DD". Arithmetic is within one year, which is all a monthly
# reconciliation needs; crossing a year boundary raises.
_MONTH_DAYS = [31] * 6 + [30] * 5 + [29]


def _parse(s: str) -> tuple[int, int, int]:
    y, m, d = (int(p) for p in norm(s).split("/"))
    return y, m, d


def day_of_year(s: str) -> int:
    _, m, d = _parse(s)
    return sum(_MONTH_DAYS[: m - 1]) + d


def add_days(s: str, k: int) -> str:
    y, _, _ = _parse(s)
    n = day_of_year(s) + k
    if not 1 <= n <= sum(_MONTH_DAYS):
        raise ValueError(f"{s} + {k} leaves year {y}")
    m = 1
    while n > _MONTH_DAYS[m - 1]:
        n -= _MONTH_DAYS[m - 1]
        m += 1
    return f"{y:04d}/{m:02d}/{n:02d}"


def days_between(a: str, b: str) -> int:
    """b minus a, in days."""
    if _parse(a)[0] != _parse(b)[0]:
        raise ValueError("dates in different years")
    return day_of_year(b) - day_of_year(a)
