"""Pairs of different parts written to look alike, against the main engine.

For each pair the reader is as harmful as it can be: every manufacturer, with every run of tokens in
either text, is offered as the reading of both texts. The pair fails if any offer gets them merged.

    python3 tests/test_attacks.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ghateyab.engine import Run, _expand, _spans  # noqa: E402

pairs = json.loads((ROOT / "tests/attacks.json").read_text(encoding="utf-8"))
base = json.loads((ROOT / "data/factories.json").read_text(encoding="utf-8"))
brands = {**base["brands"], "ABB": ["ABB"], "Wika": ["WIKA"], "Parker": ["PARKER"], "Legrand": ["LEGRAND"],
          "SMC": ["SMC"], "Gates": ["GATES"], "Grundfos": ["GRUNDFOS"]}


class Fixed:
    def __init__(self, brand, pn):
        self.answer = {"manufacturer": brand, "part_number": pn, "category": "other"}

    def read(self, desc, _):
        return {"parsed": self.answer, "raw": "", "cassette": ""}


def offers(text):
    t = _expand(text)
    sp = _spans(t)
    return {t[sp[i][1]:sp[j][2]] for i in range(len(sp)) for j in range(i, min(len(sp), i + 6))
            if any(c.isdigit() for c in t[sp[i][1]:sp[j][2]])}


fooled = tried = 0
for a, b in pairs:
    data = {"brands": brands, "categories": base["categories"],
            "items": [{"id": "a", "desc": a}, {"id": "b", "desc": b}]}
    hit = None
    for brand in brands:
        for pn in offers(a) | offers(b):
            tried += 1
            run = Run(data, "ghateyab", Fixed(brand, pn))
            run.read_all()
            if any(len(g) > 1 for g in run.groups()):
                hit = f"{brand} {pn}"
    if hit:
        fooled += 1
        print("FOOLED", a, "|", b, "| reading", hit)
print(f"engine: {fooled} wrong merges on {len(pairs)} attacks, {tried} hostile readings tried")
sys.exit(1 if fooled else 0)
