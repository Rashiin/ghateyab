"""Score a run against the truth. Only this module reads the truth."""
from itertools import combinations

from .forecast import simulate


def _pairs(groups):
    return {tuple(sorted(p)) for g in groups for p in combinations(g, 2)}


def score(result: dict, truth: dict, items: list[dict], request_truth: dict) -> dict:
    part = {i: t["part"] for i, t in truth.items()}
    ident = {i for i, t in truth.items() if t["identifiable"]}
    by_part = {}
    for i in truth:
        by_part.setdefault(part[i], []).append(i)
    true_pairs = _pairs(by_part.values())
    true_ident_pairs = {p for p in true_pairs if p[0] in ident and p[1] in ident}

    pred = _pairs(result["groups"])
    wrong = {p for p in pred if part[p[0]] != part[p[1]]}
    right = pred - wrong
    unsupported = {p for p in right if not (p[0] in ident and p[1] in ident)}
    found = right - unsupported
    mixed_groups = [g for g in result["groups"] if len({part[i] for i in g}) > 1]

    req = {"right": 0, "wrong": 0, "missed": 0, "right_value": 0, "wrong_value": 0, "verdicts": {}}
    for r in result.get("requests", []):
        t = request_truth[r["id"]]
        if r["status"] in ("covered", "no_spare"):
            ok = {part[i] for i in r["group"]} == {t["part"]}
            v = "right" if ok else "wrong"
            req[f"{v}_value"] += r["value"]
        elif r["status"] == "need_number":
            v = "right" if not t["identifiable"] else "missed"
        elif r["status"] == "equivalent":
            v = "right" if t["part"] not in {part[i] for i in r["group"]} else "missed"
        else:
            held = t["part"] is not None and any(part[i] == t["part"] and i in ident for i in part)
            v = "missed" if held else "right"
        req[v] += 1
        req["verdicts"][r["id"]] = v

    f = result["findings"]
    dangerous = [b for b in f["buys"] if len({part[i] for i in b["group"]}) > 1]
    dangerous += [x for x in f["idle"] if len({part[i] for i in x["group"]}) > 1]
    return {
        "pairs_true_identifiable": len(true_ident_pairs),
        "pairs_found": len(found),
        "pairs_wrong": len(wrong),
        "pairs_unsupported": len(unsupported),
        "pairs_missed": len(true_ident_pairs - found),
        "recall_pct": round(100 * len(found) / len(true_ident_pairs), 1) if true_ident_pairs else 0.0,
        "mixed_groups": mixed_groups,
        "dangerous_suggestions": len(dangerous),
        "dangerous_value": sum(x["value"] for x in dangerous),
        "safe_buy_value": f["buy_value"] - sum(b["value"] for b in dangerous if b in f["buys"]),
        "wrong_pairs": sorted(wrong),
        "requests": req,
    }


def score_stock(items: dict, levels: dict, pools: list, truth: dict) -> dict:
    """Run a stock policy over the 24 months the truth holds and nobody planned with."""
    future = {i: t["future"] for i, t in truth.items()}
    part = {i: t["part"] for i, t in truth.items()}
    return simulate(items, levels, pools, future, part)
