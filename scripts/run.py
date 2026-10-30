"""Build the five factories' lists, run every configuration, score each against the truth.

    python3 scripts/run.py                 # model readings replayed from cassettes
    python3 scripts/run.py --model record  # ask the local model and record its readings
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ghateyab.engine import Run  # noqa: E402
from ghateyab import forecast  # noqa: E402
from ghateyab.evaluate import score, score_stock  # noqa: E402
from ghateyab.generate import build  # noqa: E402
from ghateyab.model import LiarModel, LocalModel  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", choices=["replay", "record", "live"], default="replay")
    ap.add_argument("--name", default="qwen2.5:7b-instruct")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds to rest after each live model call")
    args = ap.parse_args()

    data = build()
    truth, parts, request_truth = data.pop("truth"), data.pop("parts"), data.pop("request_truth")
    (ROOT / "data").mkdir(exist_ok=True)
    (ROOT / "data/factories.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "data/truth.json").write_text(json.dumps({"items": truth, "requests": request_truth, "parts": parts}, ensure_ascii=False, indent=1),
                                          encoding="utf-8")
    runs = ROOT / "runs"
    runs.mkdir(exist_ok=True)

    # What a perfect reader would find if every description were complete: the ceiling.
    ideal_groups = {}
    for iid, t in truth.items():
        ideal_groups.setdefault(t["part"], []).append(iid)
    ideal = Run(data, "exact_text")
    ceiling = ideal.findings(list(ideal_groups.values()))

    plan = [("exact_text", None), ("fuzzy_text", None),
            ("ghateyab", LocalModel(args.model, ROOT / "cassettes" / args.name.replace(":", "_"), args.name,
                                    pause=args.pause)),
            ("ghateyab_liar", LiarModel())]
    summary = {"model": args.name, "items": len(data["items"]), "requests": len(data["requests"]),
               "per_factory": {f: sum(1 for i in data["items"] if i["factory"] == f) for f in data["factories"]},
               "ceiling_buy_value": ceiling["buy_value"], "ceiling_idle_value": ceiling["idle_value"], "runs": {}}
    groups_of = {}
    print(f"{'run':14} {'found':>6} {'wrong':>6} {'unsup':>6} {'missed':>7} {'recall':>7} {'buy value':>16} {'danger':>7} {'calls':>6}")
    for label, model in plan:
        config = "ghateyab" if label.startswith("ghateyab") else label
        result = Run(data, config, model).run()
        groups_of[label] = result["groups"]
        s = score(result, truth, data["items"], request_truth)
        result["score"], result["label"] = s, label
        (runs / f"{label}.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
        summary["runs"][label] = {k: v for k, v in s.items() if k not in ("mixed_groups", "wrong_pairs", "requests")}
        summary["runs"][label]["requests"] = {k: v for k, v in s["requests"].items() if k != "verdicts"}
        summary["runs"][label].update(buy_value=result["findings"]["buy_value"],
                                      idle_value=result["findings"]["idle_value"],
                                      duplicates=len(result["findings"]["duplicates"]),
                                      review=len(result["suggestions"]),
                                      model_calls=result["model_calls"], model_ms=result["model_ms"])
        print(f"{label:14} {s['pairs_found']:>6} {s['pairs_wrong']:>6} {s['pairs_unsupported']:>6} {s['pairs_missed']:>7} "
              f"{s['recall_pct']:>6}% {result['findings']['buy_value']:>16,} {s['dangerous_suggestions']:>7} {result['model_calls']:>6}")
    print("requests", {k: {kk: vv for kk, vv in v["requests"].items()} for k, v in summary["runs"].items()})
    print(f"ceiling buy value {ceiling['buy_value']:,}  idle {ceiling['idle_value']:,}")
    # The liar picks its moves at random, so one seed could be lucky. Run it under more seeds.
    worst = 0
    for seed in range(1, LIAR_SEEDS + 1):
        sc = score(Run(data, "ghateyab", LiarModel(seed)).run(), truth, data["items"], request_truth)
        worst = max(worst, sc["pairs_wrong"] + sc["requests"]["wrong"] + sc["dangerous_suggestions"])
    summary["liar_seeds"] = {"seeds": LIAR_SEEDS, "worst_wrong": worst}
    print(f"liar over {LIAR_SEEDS} seeds: worst wrong {worst}")
    summary["stock"] = stock(data, truth, groups_of, runs)
    (runs / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")


LIAR_SEEDS = 20

# Grid for the service-versus-capital curve. The headline target, forecast.SERVICE, was fixed first.
SERVICE_GRID = (0.8, 0.9, 0.95, 0.98)
RULE_GRID = (1, 2, 3, 4, 6, 9, 12)


def stock(data, truth, groups_of, runs) -> dict:
    """Set stock levels from history, then score them on the 24 months nobody planned with."""
    items = {i["id"]: i for i in data["items"]}
    ideal = {}
    for iid, t in truth.items():
        if t["identifiable"]:
            ideal.setdefault(t["part"], []).append(iid)
    pooled_on = {"ghateyab": groups_of["ghateyab"], "fuzzy_text": groups_of["fuzzy_text"],
                 "ideal": list(ideal.values())}
    out = {"service": forecast.SERVICE, "policies": {}, "curve": {"rule": [], "site": [], "pooled": []}}
    base = forecast.plan(items, pooled_on["ghateyab"])
    cases = [("rule", base["levels"]["rule"], []), ("site", base["levels"]["site"], [])]
    for name, groups in pooled_on.items():
        pl = base if name == "ghateyab" else forecast.plan(items, groups)
        cases.append((f"pooled_{name}", pl["levels"]["pooled"], pl["pools"]))
    for name, lv, pools in cases:
        out["policies"][name] = {**score_stock(items, lv, pools, truth), "level_value": forecast.value(items, lv),
                                 "pools": len(pools), **forecast.excess_today(items, lv, pools)}
    for k in RULE_GRID:
        lv = {i: forecast.rule_level(it, k) for i, it in items.items()}
        out["curve"]["rule"].append({"x": k, **score_stock(items, lv, [], truth)})
    for sv in SERVICE_GRID:
        pl = forecast.plan(items, pooled_on["ghateyab"], sv)
        out["curve"]["site"].append({"x": sv, **score_stock(items, pl["levels"]["site"], [], truth)})
        out["curve"]["pooled"].append({"x": sv, **score_stock(items, pl["levels"]["pooled"], pl["pools"], truth)})
    classes = {}
    for d in base["detail"].values():
        classes[d["class"]] = classes.get(d["class"], 0) + 1
    out["classes"] = classes
    (runs / "stock.json").write_text(json.dumps({
        "levels": base["levels"], "pools": base["pools"], "detail": base["detail"]}, ensure_ascii=False), encoding="utf-8")
    for name, r in out["policies"].items():
        print(f"stock {name:18} fill {r['fill_pct']:>5}%  stockouts {r['stockouts']:>4}  wrong transfers {r['wrong_transfers']:>3}"
              f"  avg stock {r['avg_stock_value']:>15,}")
    return out


if __name__ == "__main__":
    main()
