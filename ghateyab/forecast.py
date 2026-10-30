"""Stock levels for spare parts, set by code from each item's consumption history.

No model is involved here. The model's only job in Ghateyab is reading descriptions; once items
are identified, how much of a part the group should hold is a statistics question.

Every policy gives each item an order-up-to level: each month a store orders back up to it, and
the order arrives after the part's lead time. Three policies are compared.

* rule: average monthly use over the last year times lead time plus one month. This is the rule
  the engine uses for spare stock, and the one most stores keep in a spreadsheet.
* site: the level that covers lead-time demand in SERVICE of cases, for each store alone. The
  mean comes from the Syntetos-Boylan forecast and the shape from resampling past months.
* pooled: the same, for the whole group at once, for parts identified as the same in several
  factories. A store that runs short borrows from another. Pooled demand is steadier than each
  store's demand, so the group needs less stock for the same service.
"""
import hashlib
import math
import random

SERVICE = 0.95  # share of lead-time windows a level must cover, chosen before any run
ALPHA = 0.15  # smoothing for the Syntetos-Boylan forecast
WINDOW = 24  # months resampled for the shape of lead-time demand
DRAWS = 2000
POLICIES = ("rule", "site", "pooled")

# Syntetos-Boylan-Croston cut-offs on the average interval between uses and the squared CV of use size.
ADI_CUT, CV2_CUT = 1.32, 0.49
CLASS_FA = {"smooth": "منظم", "erratic": "نامنظم", "intermittent": "گاه‌به‌گاه", "lumpy": "کپه‌ای", "none": "بی‌مصرف"}


def classify(hist: list[int]) -> dict:
    uses = [v for v in hist if v]
    if not uses:
        return {"class": "none", "adi": None, "cv2": None}
    adi = len(hist) / len(uses)
    mean = sum(uses) / len(uses)
    cv2 = (sum((v - mean) ** 2 for v in uses) / len(uses)) / mean ** 2
    if adi < ADI_CUT:
        c = "smooth" if cv2 < CV2_CUT else "erratic"
    else:
        c = "intermittent" if cv2 < CV2_CUT else "lumpy"
    return {"class": c, "adi": round(adi, 2), "cv2": round(cv2, 2)}


def sba(hist: list[int], alpha: float = ALPHA) -> float:
    """Croston's method with the Syntetos-Boylan bias correction: expected use per month."""
    z = x = None
    gap = 0
    for v in hist:
        gap += 1
        if v:
            if z is None:
                z, x = float(v), float(gap)
            else:
                z += alpha * (v - z)
                x += alpha * (gap - x)
            gap = 0
    if z is None:
        return 0.0
    return (1 - alpha / 2) * z / x


def _rng(key: str) -> random.Random:
    return random.Random(int(hashlib.sha256(key.encode()).hexdigest()[:12], 16))


def level(hists: list[list[int]], months: int, key: str, service: float = SERVICE) -> int:
    """Order-up-to level covering demand over `months` months in `service` of resampled cases.

    hists holds one history per store; months are resampled jointly, so stores that use a part in
    the same month stay together. The resampled total is rescaled so its mean matches the
    Syntetos-Boylan forecast, which follows a change of rate faster than a plain average does.
    """
    total = [sum(h[t] for h in hists) for t in range(len(hists[0]))]
    recent = total[-WINDOW:]
    if not any(recent):
        return 0
    forecast = sum(sba(h) for h in hists)
    mean_recent = sum(recent) / len(recent)
    scale = forecast / mean_recent if mean_recent else 1.0
    rng = _rng(key)
    draws = sorted(sum(rng.choice(recent) for _ in range(months)) * scale for _ in range(DRAWS))
    return math.ceil(draws[min(DRAWS - 1, int(service * DRAWS))] - 1e-9)


def rule_level(item: dict, safety_months: int = 1) -> int:
    return math.ceil(item["used_12m"] / 12 * (item["lead_months"] + safety_months))


def split(total: int, shares: dict[str, float]) -> dict[str, int]:
    """Split a group level over stores in proportion to their forecast use, largest remainders first."""
    s = sum(shares.values())
    if not s:
        return {k: 0 for k in shares}
    raw = {k: total * v / s for k, v in shares.items()}
    out = {k: math.floor(v) for k, v in raw.items()}
    for k in sorted(raw, key=lambda k: raw[k] - out[k], reverse=True)[: total - sum(out.values())]:
        out[k] += 1
    return out


def plan(items: dict[str, dict], groups: list[list[str]], service: float = SERVICE) -> dict:
    """Levels for every item under every policy, and the pools a short store may borrow from.

    groups are the engine's groups of items it treats as one part. Pooling only ever happens
    inside such a group, so it is exactly as safe as the grouping it is given.
    """
    levels = {p: {} for p in POLICIES}
    detail = {}
    for iid, it in items.items():
        levels["rule"][iid] = rule_level(it)
        levels["site"][iid] = level([it["history"]], it["lead_months"] + 1, iid, service)
        detail[iid] = {**classify(it["history"]), "forecast": round(sba(it["history"]), 2)}
    pools = []
    for g in groups:
        if len(g) < 2 or len({items[i]["factory"] for i in g}) < 2:
            for i in g:
                levels["pooled"][i] = levels["site"][i]
            continue
        lead = max(items[i]["lead_months"] for i in g)
        total = level([items[i]["history"] for i in g], lead + 1, "|".join(g), service)
        shares = {i: sba(items[i]["history"]) or 1e-6 for i in g}
        levels["pooled"].update(split(total, shares))
        pools.append(g)
    for iid in items:
        levels["pooled"].setdefault(iid, levels["site"][iid])
    return {"levels": levels, "pools": pools, "detail": detail}


def value(items: dict[str, dict], lv: dict[str, int]) -> int:
    return sum(lv[i] * items[i]["price"] for i in items)


def excess_today(items: dict[str, dict], lv: dict[str, int], pools: list[list[str]]) -> dict:
    """Stock on the shelf today above what a policy would hold, counted per part across a pool."""
    seen, freed, short = set(), 0, 0
    for g in pools + [[i] for i in items]:
        g = [i for i in g if i not in seen]
        if not g:
            continue
        seen.update(g)
        stock = sum(items[i]["stock"] for i in g)
        need = sum(lv[i] for i in g)
        price = max(items[i]["price"] for i in g)
        freed += max(0, stock - need) * price
        short += max(0, need - stock) * price
    return {"above_level": freed, "below_level": short}


def simulate(items: dict[str, dict], lv: dict[str, int], pools: list[list[str]],
             future: dict[str, list[int]], part: dict[str, str]) -> dict:
    """Run a policy forward over future demand. Only the evaluation calls this, with the truth.

    Each month a store receives what is due, orders back up to its level, then meets demand from
    its own shelf. A shortfall is borrowed from the store in its pool with the most on hand. If
    that store's item is in truth a different part, the borrowed part does not fit: the transfer
    is counted as wrong and the shortfall stays.
    """
    months = len(next(iter(future.values())))
    pool_of = {i: g for g in pools for i in g}
    on = {i: lv[i] for i in items}
    pipe = {i: [] for i in items}  # (arrival month, qty)
    demanded = served = short_events = wrong = moved = 0
    short_value = held_value = 0
    for t in range(months):
        for i in items:
            due = sum(q for m, q in pipe[i] if m == t)
            pipe[i] = [(m, q) for m, q in pipe[i] if m != t]
            on[i] += due
            gap = lv[i] - on[i] - sum(q for _, q in pipe[i])
            if gap > 0:
                pipe[i].append((t + items[i]["lead_months"], gap))
        for i in items:
            d = future[i][t]
            if not d:
                continue
            demanded += d
            take = min(on[i], d)
            on[i] -= take
            left = d - take
            for j in sorted((j for j in pool_of.get(i, []) if j != i), key=lambda j: -on[j]):
                if not left or not on[j]:
                    break
                if part[j] != part[i]:
                    wrong += 1
                    break
                k = min(on[j], left)
                on[j] -= k
                left -= k
                moved += k
            served += d - left
            if left:
                short_events += 1
                short_value += left * items[i]["price"]
        held_value += sum(on[i] * items[i]["price"] for i in items)
    return {"demanded": demanded, "served": served,
            "fill_pct": round(100 * served / demanded, 1) if demanded else 100.0,
            "stockouts": short_events, "short_value": short_value, "transfers": moved,
            "wrong_transfers": wrong, "avg_stock_value": round(held_value / months)}
