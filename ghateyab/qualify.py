"""What a description says besides the manufacturer and the part number.

Two items with the same number are the same part only if the rest of their descriptions agrees.
«SKF 6205-2RS لقی سه», «پایه کنتاکتور زیمنس 3RT2025-1BB40» and a coil at another voltage all carry
a number that is written elsewhere for a different part. The words that are known to be harmless are
in tool/vocab.js, shared with the browser tool. Any other word blocks the merge.
"""
import json
import re
from pathlib import Path

from .text import norm

_raw = (Path(__file__).resolve().parent.parent / "tool" / "vocab.js").read_text(encoding="utf-8")
VOCAB = json.loads(_raw[_raw.index("{"):_raw.rindex("};") + 1])

_CHARS = "A-Z0-9\u00C0-\u00DE\u0621-\u06D3"
_UNITS = {"ولت": "V", "آمپر": "A", "کیلووات": "KW", "وات": "W", "بار": "BAR", "میلیمتر": "MM"}


def _flat(s: str) -> str:
    return re.sub(f"[^{_CHARS}]+", " ", norm(s).upper()).strip()


def _tidy(s: str) -> str:
    return " " + " ".join(re.findall(f"[{_CHARS}]+(?:[.,/][0-9]+)*", s)) + " "


KINDS = sorted(((_flat(w), k) for k, ws in VOCAB["kinds"].items() for w in ws), key=lambda x: -len(x[0]))
PLACES = sorted((_flat(w) for w in VOCAB["places"]), key=lambda x: -len(x))
ASKING = sorted((_flat(w) for w in VOCAB["asking"]), key=lambda x: -len(x))


def cuts(written: str) -> str:
    """Positions where the number is split between two digits: 1.250 is not 12.50."""
    out, n = [], 0
    for i, c in enumerate(written):
        if re.match(r"[-/.,()\s]", c):
            if i and written[i - 1].isdigit() and written[i + 1:i + 2].isdigit():
                out.append(str(n))
        else:
            n += 1
    return ",".join(out)


def leftovers(text: str, span: tuple[int, int], aliases: list[str], request: bool = False) -> dict:
    """text is already expanded; span is where the accepted part number sits in it."""
    side = [_tidy(text[:span[0]]), _tidy(text[span[1]:])]

    def drop(w):
        had = any(f" {w} " in s for s in side)
        for i in (0, 1):
            while f" {w} " in side[i]:
                side[i] = side[i].replace(f" {w} ", " ", 1)
        return had

    for a in sorted((_flat(a) for a in aliases), key=lambda x: -len(x)):
        drop(a)
    if request:
        side[0] = re.sub(r"^ \d+ (?=عدد )", " ", side[0])
        for w in ASKING:
            drop(w)
    side[1] = re.sub(r" (FOR|PARA|برای)(?= )", "", side[1])
    for w in PLACES:
        side[1] = re.sub(f" {re.escape(w)}( [0-9]{{1,2}})?(?= )", "", side[1])
    kinds = {k for w, k in KINDS if drop(w)}
    if len(kinds) > 1:
        kinds.discard("sensor")
    rest = re.sub(f"([0-9]) ({'|'.join(_UNITS)})(?= )", lambda m: m[1] + _UNITS[m[2]], side[0] + side[1])
    return {"kinds": sorted(kinds), "extras": sorted(set(rest.split())), "cuts": cuts(text[span[0]:span[1]])}


def clash(reads: list[dict]) -> str:
    """Why these readings of one number cannot be merged, or an empty string."""
    sets = [set(r["extras"]) for r in reads]
    if any(s != sets[0] for s in sets):
        words = sorted(set().union(*sets) - set.intersection(*sets))
        return "«" + "»، «".join(words) + "» فقط در بعضی از شرح‌ها آمده است"
    kinds = {k for r in reads for k in r["kinds"]}
    if kinds & {"photo sensor", "proximity sensor"}:
        kinds.discard("sensor")
    if len(kinds) > 1:
        return "شرح‌ها دو نوع کالای متفاوت را می‌گویند"
    if any(not r["kinds"] for r in reads) and kinds - set(VOCAB["usual"].get(reads[0]["brand"], [])):
        return "فقط بعضی از شرح‌ها نوع کالا را گفته‌اند و با کار معمول این سازنده نمی‌خواند"
    if len({r["cuts"] for r in reads if r["cuts"]}) > 1:
        return "جداکننده‌های شماره در جای متفاوتی آمده‌اند"
    return ""
