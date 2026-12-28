"""Group spare parts across factories.

A model reads each storekeeper's description and proposes what part it is. Code accepts the
reading only if the brand and the complete part number are written in the description itself.
Two items are the same part only when both readings were accepted, they agree, and nothing else in
the two descriptions, such as a clearance or a voltage, sets them apart (qualify.py). Everything else goes to an engineer, with what the code could and could not confirm.

Money and quantities are always computed by code from the item rows.
"""
import difflib
import math
import re

from .qualify import clash, leftovers
from .text import norm

# Persian phrases storekeepers use in place of a bearing suffix, mapped to the suffix.
SUFFIX_PHRASES = [
    (r"دو ?طرف لاستیک(ی)?|لاستیکی دو ?طرف", " 2RS "),
    (r"دو ?طرف فلزی|دو ?طرف کاور فلزی|فلزی دو ?طرف", " 2Z "),
    (r"لقی ?C ?3", " C3 "),
]
# Tokens that change which part a number denotes. A part number followed by one of these in
# the text is incomplete, so a reading that stops before it is refused.
MODIFIERS = {"C2", "C3", "C4", "P5", "P6", "2RS", "2Z", "2RSR", "DDU", "ZZ", "HT"}
# Bearing seals that are interchangeable across brands. Used only to suggest, never to merge.
SEAL_FAMILY = {"2RS": "rubber", "2RSR": "rubber", "DDU": "rubber", "2Z": "metal", "2ZR": "metal", "ZZ": "metal"}

CONFIGS = ("exact_text", "fuzzy_text", "ghateyab")
FUZZY_THRESHOLD = 0.85
REQUEST_FUZZY_THRESHOLD = 0.6  # a request is shorter and wordier than a catalogue line
SAFETY_MONTHS = 1


def _expand(text: str) -> str:
    t = norm(text).upper()
    for pat, rep in SUFFIX_PHRASES:
        t = re.sub(pat, rep, t)
    return t


def _tokens(text: str) -> list[str]:
    return [t for t in re.split(r"[\s\-/.,()]+", text) if t]


def _spans(text: str) -> list[tuple[str, int, int]]:
    return [(m.group(), m.start(), m.end()) for m in re.finditer(r"[^\s\-/.,()]+", text)]


# A metric thread size such as M18 often follows a sensor's number and is not part of it.
_THREAD = re.compile(r"M\d{1,2}")


def pn_key(pn: str) -> str:
    return "".join(_tokens(_expand(pn)))


def pn_in_text(pn: str, text: str) -> tuple[bool, str]:
    """Is the complete part number written in the text, and not cut short at either end?

    A reading is refused when the text goes on past it with what could be more of the same
    number: a known suffix, a token joined to it by a hyphen or slash, a token with a digit in
    it, or a code of one or two Latin letters outside parentheses. «SPB» in «SPB 1400»,
    «3RT2026» in «3RT2026-1AP00» and «ADN3225A» in «ADN 32 25 A P A» are all refused. The price is
    that a spec written right after a number, other than a thread size, sends the item to an
    engineer.
    """
    key = pn_key(pn)
    if not key:
        return False, "شماره قطعه خالی است"
    t = _expand(text)
    toks = _spans(t)
    for i in range(len(toks)):
        joined = ""
        for j in range(i, min(len(toks), i + 8)):
            joined += toks[j][0]
            if joined == key:
                if i and not re.search(r"\s", t[toks[i - 1][2]:toks[i][1]]):
                    return False, f"پیش از شماره، «{toks[i - 1][0]}» به آن چسبیده که در خوانش نیست"
                if j + 1 < len(toks):
                    nxt, gap = toks[j + 1][0], t[toks[j][2]:toks[j + 1][1]]
                    if nxt in MODIFIERS:
                        return False, f"پس از شماره، پسوند «{nxt}» آمده که در خوانش نیست"
                    if not re.search(r"\s", gap):
                        return False, f"پس از شماره، «{nxt}» به آن چسبیده که در خوانش نیست"
                    # «V» in «V-BELT» starts a word, so a short code joined onward by a hyphen is not counted.
                    short_code = (re.fullmatch(r"[A-Z]{1,2}", nxt) and "(" not in gap
                                  and t[toks[j + 1][2]:toks[j + 1][2] + 1] != "-")
                    if (re.search(r"\d", nxt) and not _THREAD.fullmatch(nxt)) or short_code:
                        return False, f"پس از شماره، «{nxt}» آمده که شاید بخشی از شماره باشد"
                return True, "شماره کامل در شرح آمده است"
            if not key.startswith(joined):
                break
    return False, "این شماره در شرح نیامده است"


def pn_span(pn: str, text: str) -> tuple[int, int]:
    """Where an accepted part number sits in the expanded text."""
    key, toks = pn_key(pn), _spans(_expand(text))
    for i in range(len(toks)):
        joined = ""
        for j in range(i, min(len(toks), i + 8)):
            joined += toks[j][0]
            if joined == key:
                return toks[i][1], toks[j][2]
            if not key.startswith(joined):
                break
    raise ValueError(f"{pn} is not in {text}")


def rest_of(pn: str, brand: str, brands: dict, text: str, request: bool = False) -> dict:
    return leftovers(_expand(text), pn_span(pn, text), brands[brand], request)


def brand_in_text(brand: str, brands: dict, text: str) -> bool:
    t = norm(text).upper().replace("‌", " ")
    return any(norm(a).upper() in t for a in brands.get(brand, []))


def bearing_base(pn: str):
    """('6205', 'rubber') for 6205-2RS, 6205-2RSR or 6205DDU; None when not a plain seal bearing."""
    m = re.fullmatch(r"(\d{4,5})(2RS|2RSR|DDU|2Z|2ZR|ZZ)", pn_key(pn))
    return (m.group(1), SEAL_FAMILY[m.group(2)]) if m else None


class _UF:
    def __init__(self, ids):
        self.p = {i: i for i in ids}

    def find(self, x):
        while self.p[x] != x:
            self.p[x] = self.p[self.p[x]]
            x = self.p[x]
        return x

    def union(self, a, b):
        self.p[self.find(a)] = self.find(b)

    def groups(self):
        out = {}
        for i in self.p:
            out.setdefault(self.find(i), []).append(i)
        return [sorted(g) for g in out.values()]


class Run:
    def __init__(self, data: dict, config: str, model=None):
        assert config in CONFIGS
        self.d, self.config, self.model = data, config, model
        self.items = {i["id"]: i for i in data["items"]}
        self.reads: dict[str, dict] = {}

    # readings
    def read_all(self):
        for iid, it in self.items.items():
            out = self.model.read(it["desc"], list(self.d["brands"]))
            p = out["parsed"] or {}
            brand = str(p.get("manufacturer", "unknown"))
            pn = str(p.get("part_number", "")).strip()
            cat = str(p.get("category", "other"))
            checks = []
            b_ok = brand in self.d["brands"] and brand_in_text(brand, self.d["brands"], it["desc"])
            checks.append({"check": "نام سازنده در شرح آمده است", "ok": b_ok, "detail": brand})
            pn_ok, why = pn_in_text(pn, it["desc"]) if pn else (False, "مدل شماره‌ای نخواند")
            checks.append({"check": "شمارهٔ قطعهٔ کامل در شرح آمده است", "ok": pn_ok, "detail": f"{pn} · {why}" if pn else why})
            self.reads[iid] = {"category": cat if cat in self.d["categories"] else "other", "brand": brand,
                               "part_number": pn, "brand_ok": b_ok, "pn_ok": pn_ok,
                               "identified": b_ok and pn_ok, "checks": checks,
                               "raw": out["raw"], "cassette": out["cassette"]}
            self.reads[iid].update(rest_of(pn, brand, self.d["brands"], it["desc"]) if b_ok and pn_ok
                                   else {"kinds": [], "extras": [], "cuts": ""})

    # grouping
    def groups(self) -> list[list[str]]:
        ids = list(self.items)
        uf = _UF(ids)
        if self.config == "exact_text":
            seen = {}
            for i in ids:
                k = norm(self.items[i]["desc"]).upper()
                if k in seen:
                    uf.union(i, seen[k])
                seen.setdefault(k, i)
        elif self.config == "fuzzy_text":
            keys = {i: norm(self.items[i]["desc"]).upper() for i in ids}
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    r = difflib.SequenceMatcher(None, keys[ids[a]], keys[ids[b]]).ratio()
                    if r >= FUZZY_THRESHOLD:
                        uf.union(ids[a], ids[b])
        else:
            same = {}
            for i in ids:
                r = self.reads[i]
                if r["identified"]:
                    same.setdefault((r["brand"], pn_key(r["part_number"]), tuple(r["extras"])), []).append(i)
            for g in same.values():
                if not clash([self.reads[i] for i in g]):
                    for i in g[1:]:
                        uf.union(i, g[0])
        return uf.groups()

    def suggestions(self, groups) -> list[dict]:
        """Possible equivalents for an engineer to confirm: never merged automatically."""
        if self.config != "ghateyab":
            return []
        out = []
        by_base = {}
        for g in groups:
            r = self.reads[g[0]]
            if r["identified"] and r["category"] == "bearing" and bearing_base(r["part_number"]):
                by_base.setdefault(bearing_base(r["part_number"]), []).append(g)
        for base, gs in by_base.items():
            if len(gs) > 1:
                out.append({"kind": "equivalent", "groups": gs,
                            "text": f"بلبرینگ {base[0]} با آب‌بند {'لاستیکی' if base[1] == 'rubber' else 'فلزی'} از چند سازنده؛ "
                                    "ابعاد استاندارد یکی است ولی جایگزینی را مهندس تأیید کند"})
        for iid, r in self.reads.items():
            if r["identified"]:
                continue
            hint = None
            if r["pn_ok"] and not r["brand_ok"] and r["category"] == "bearing" and bearing_base(r["part_number"]):
                base = bearing_base(r["part_number"])
                hint = [g for g in by_base.get(base, [])]
            out.append({"kind": "unidentified", "item": iid, "related": hint or [],
                        "text": "شرح برای شناسایی قطعی کافی نیست: " +
                                ("سازنده نیامده است" if r["pn_ok"] and not r["brand_ok"] else
                                 "شمارهٔ کامل قطعه نیامده است")})
        return out

    def _spare(self, rows):
        """Per factory: stock beyond what it needs for the lead time plus a safety month."""
        lead = max(r["lead_months"] for r in rows)
        spare = {}
        for r in rows:
            spare.setdefault(r["factory"], [0, 0])
            spare[r["factory"]][0] += r["stock"]
            spare[r["factory"]][1] += r["used_12m"]
        return {f: max(0, stock - math.ceil(used / 12 * (lead + SAFETY_MONTHS))) for f, (stock, used) in spare.items()}

    # purchase requests
    def check_requests(self, groups) -> list[dict]:
        """For each new purchase request, is the part already spare somewhere in the group?"""
        group_of = {i: g for g in groups for i in g}
        out = []
        for req in self.d.get("requests", []):
            res = {"id": req["id"], "factory": req["factory"], "qty": req["qty"], "group": [], "sources": [],
                   "value": 0, "checks": [], "raw": None}
            if self.config == "ghateyab":
                o = self.model.read(req["text"], list(self.d["brands"]))
                p = o["parsed"] or {}
                brand, pn = str(p.get("manufacturer", "unknown")), str(p.get("part_number", "")).strip()
                b_ok = brand in self.d["brands"] and brand_in_text(brand, self.d["brands"], req["text"])
                pn_ok, why = pn_in_text(pn, req["text"]) if pn else (False, "مدل شماره‌ای نخواند")
                res["raw"] = o["raw"]
                res["checks"] = [{"check": "نام سازنده در درخواست آمده است", "ok": b_ok, "detail": brand},
                                 {"check": "شمارهٔ قطعهٔ کامل در درخواست آمده است", "ok": pn_ok,
                                  "detail": f"{pn} · {why}" if pn else why}]
                if not (b_ok and pn_ok):
                    res["status"] = "need_number"
                    out.append(res)
                    continue
                key = (brand, pn_key(pn))
                same = [i for i, r in self.reads.items() if r["identified"] and (r["brand"], pn_key(r["part_number"])) == key]
                res["reading"] = f"{brand} {pn}"
                if not same:
                    base = bearing_base(pn) if p.get("category") == "bearing" else None
                    eq = [i for i, r in self.reads.items() if base and r["identified"]
                          and bearing_base(r["part_number"]) == base]
                    res["status"] = "equivalent" if eq else "not_in_group"
                    res["group"] = eq
                    out.append(res)
                    continue
                rest = {"brand": brand, **rest_of(pn, brand, self.d["brands"], req["text"], request=True)}
                fits = [i for i in same if not clash([rest, self.reads[i]])]
                res["checks"].append({"check": "بقیهٔ درخواست با شرح انبار می‌خواند", "ok": bool(fits),
                                      "detail": "" if fits else clash([rest, self.reads[same[0]]])})
                if not fits:
                    res["status"] = "need_number"
                    out.append(res)
                    continue
                res["group"] = group_of[fits[0]]
            else:
                key = norm(req["text"]).upper()
                scored = []
                for i, it in self.items.items():
                    r = difflib.SequenceMatcher(None, key, norm(it["desc"]).upper()).ratio()
                    limit = 0.999 if self.config == "exact_text" else REQUEST_FUZZY_THRESHOLD
                    if r >= limit:
                        scored.append((r, i))
                if not scored:
                    res["status"] = "not_in_group"
                    out.append(res)
                    continue
                res["group"] = group_of[max(scored)[1]]
            rows = [self.items[i] for i in res["group"]]
            spare = self._spare(rows)
            left = req["qty"]
            for f, s in sorted(spare.items(), key=lambda kv: (kv[0] != req["factory"], -kv[1])):
                if s and left:
                    take = min(s, left)
                    res["sources"].append({"factory": f, "qty": take, "own": f == req["factory"]})
                    left -= take
            covered = req["qty"] - left
            res["value"] = covered * max(r["price"] for r in rows)
            res["status"] = "covered" if covered else "no_spare"
            out.append(res)
        return out

    # money
    def findings(self, groups) -> dict:
        """Purchases another factory can cover, idle stock others use, duplicates inside a factory."""
        buys, idle, dups = [], [], []
        for g in groups:
            if len(g) < 2:
                continue
            rows = [self.items[i] for i in g]
            by_f = {}
            for r in rows:
                by_f.setdefault(r["factory"], []).append(r)
            for f, rs in by_f.items():
                if len(rs) > 1:
                    dups.append({"factory": f, "items": [r["id"] for r in rs]})
            lead = max(r["lead_months"] for r in rows)
            price = max(r["price"] for r in rows)
            spare = {}
            for f, rs in by_f.items():
                stock = sum(r["stock"] for r in rs)
                monthly = sum(r["used_12m"] for r in rs) / 12
                need = math.ceil(monthly * (lead + SAFETY_MONTHS))
                spare[f] = max(0, stock - need)
            for f, rs in by_f.items():
                want = sum(r["open_request"] for r in rs)
                if not want:
                    continue
                left = want
                sources = []
                for g2, s in sorted(spare.items(), key=lambda kv: -kv[1]):
                    if g2 == f or not s or not left:
                        continue
                    take = min(s, left)
                    sources.append({"factory": g2, "qty": take,
                                    "items": [r["id"] for r in by_f[g2]]})
                    spare[g2] -= take
                    left -= take
                if sources:
                    qty = want - left
                    buys.append({"factory": f, "items": [r["id"] for r in rs], "qty": qty,
                                 "value": qty * price, "sources": sources, "group": g})
            for f, rs in by_f.items():
                if sum(r["used_12m"] for r in rs) == 0 and sum(r["stock"] for r in rs) > 0:
                    users = [f2 for f2, rs2 in by_f.items() if f2 != f and sum(r["used_12m"] for r in rs2)]
                    if users:
                        qty = sum(r["stock"] for r in rs)
                        idle.append({"factory": f, "items": [r["id"] for r in rs], "qty": qty,
                                     "value": qty * price, "users": users, "group": g})
        return {"buys": buys, "idle": idle, "duplicates": dups,
                "buy_value": sum(b["value"] for b in buys), "idle_value": sum(i["value"] for i in idle)}

    def run(self) -> dict:
        if self.config == "ghateyab":
            self.read_all()
        groups = self.groups()
        return {"config": self.config, "groups": [g for g in groups if len(g) > 1],
                "reads": self.reads, "suggestions": self.suggestions(groups),
                "findings": self.findings(groups), "requests": self.check_requests(groups),
                "model_calls": getattr(self.model, "calls", 0), "model_ms": getattr(self.model, "ms", 0)}
